# SliceMate-mcp v2.8.12: Technical Documentation

Documents v2.8.12. Sections marked "Added in" or "since" describe the version in which a part was introduced.

## 1. Overview

SliceMate-mcp (formerly PrusaSlicer Live MCP) is a local Model Context Protocol server that lets Claude read and change settings in the project currently open in PrusaSlicer, live, on Windows. It drives the running PrusaSlicer window through Win32 messages only: no cloud service, no preset files, no use of the real mouse or keyboard focus.

| Item | Value |
| --- | --- |
| Version | 2.8.12 |
| Target | PrusaSlicer 2.9.8 with the interface set to English, FFF printers, Windows 11 26H2 64-bit |
| Tested on | PrusaSlicer 2.9.8 (English) and Prusa CORE One+ Gen2, Windows 11 26H2, monitors at 216 DPI (5K) and 144 DPI. Other setups may work but are untested |
| Transport | MCP over stdio, started by the Claude desktop app via `uv run` |
| Size | One Python file, 2 JSON data files, test suite, manual builder |

**Design goals**

- **Live, in the open project:** changes go to the GUI fields exactly as a user would make them, so PrusaSlicer's own validation, dependency logic and unsaved-changes tracking stay in charge.
- **Invisible to the user's work:** inputs are posted to PrusaSlicer's windows; the real cursor, the focus and other applications are never touched. PrusaSlicer may be behind other windows, on any monitor, or minimized.
- **Verified:** every write is read back and reported as before / after / ok.
- **Safe by default:** PrusaSlicer dialogs are never answered by the tool, greyed-out and G-code fields are refused, risky menu commands need explicit confirmation.
- **Knowing, not searching:** a persistent index tells where each of 364 GUI settings lives; a manual of 589 settings explains them and their dependencies.

**Why not the existing MCPs?** Open-source PrusaSlicer MCPs (for example PrusaMCP, OpenGalatea) work on config files or the command-line slicer. They cannot change the project that is open in the GUI, which was the core requirement.

## 2. Abilities

The server exposes 88 MCP tools in twenty-two groups. Every tool returns a JSON object; failures come back as `{"ok": false, "error": ...}`, never as a server exception.

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Status | `prusaslicer_status` | none | Running?, project name, unsaved-changes flag, shown page, monitor DPI, PrusaSlicer and MCP version, version warning | read only |
| Settings | `get_setting` | `key`, `tab`? | Value, field type, page, enabled (greyed out?), multiline flag | navigates |
| Settings | `set_setting` | `key`, `value`, `tab`?, `dry_run` | Writes one value, reads it back: before, after, ok, modified, method | writes |
| Settings | `set_settings` | `settings` {key: value}, `tab`?, `dry_run`, `ignore_warnings` | Batch in dependency order with a dialog pre-check; returns plan, warnings, order written, results; stops at the first error or dialog | writes |
| Settings | `list_pages` | `tab` | Page tree of print / filament / printer | navigates |
| Settings | `list_page_settings` | `tab`?, `page`? | All keys on a page with type, value, enabled | navigates |
| Slicing | `slice_and_report` | `wait_s` (300) | Clicks "Slice now", waits, returns time (normal / stealth, text + seconds), filament m / mm³ / g (incl. spool), cost | slices |
| Slicing | `read_slice_info` | none | Same results without slicing; `sliced: false` when the slice is stale | read only |
| Snapshots | `snapshot_save` | `name`, `note` | Saves all values and presets of the open project (\~30 s) | navigates |
| Snapshots | `snapshot_list` | none | Saved snapshots with date, project, presets, note | none |
| Snapshots | `snapshot_diff` | `name`, `other`? | Changes between a snapshot and the live project or another snapshot | navigates |
| Snapshots | `snapshot_restore` | `name`, `dry_run` | Undo: writes differing values back as a batch; reports preset changes first | writes |
| Index | `show_setting` | `key`, `tab`?, `seconds`, `switch_mode` | Learning mode: opens the page, scrolls to the setting, draws a frame around it; no value is changed, the view stays there | navigates |
| Index | `where_is` | `key` | Tab and page from the index, no GUI action | none |
| Index | `rebuild_index` | none | Walks all pages (\~25-30 s), saves the index, restores the user's view | navigates |
| Manual | `explain_setting` | `key`, `include_current` | Definition, unit, range, values, default, location, dependencies, warnings, note; optionally the live value | optional |
| Manual | `search_settings` | `query`, `limit` | Ranked word search over keys, labels, descriptions, notes | none |
| Manual | `manual_rules` | none | General rules, all 8 warning dialogs, sources | none |
| Presets | `list_presets` | `tab` | All preset names of a tab's list (OCR), nothing selected | reads list |
| Presets | `select_preset` | `tab`, `name`, `dry_run` | Selects by full or partial name, refuses ambiguous names, verifies | writes |
| Menu | `list_menu` | none | All menu bar entries with path, command id, enabled, checked | read only |
| Menu | `run_menu` | `path`, `confirm` | Runs a menu command; risky ones return `needs_confirmation` | runs command |

**Added in 1.11.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Preset changes | `preset_changes` | `tabs`?, `include_system` | Every value that differs from the saved preset (and optionally from the system preset), with tab, page and current value (\~8 s) | navigates |
| GUI mode | `gui_mode` | `mode`? | Reads or sets Beginner / Normal / Expert; get and set switch up automatically for hidden settings and back | switches mode |
| Recipes | `recipe_list` | none | Saved recipes with description and values | none |
| Recipes | `recipe_save` | `name`, `settings`? or `from_snapshot`?, `description` | Saves a named value set; typos in keys are refused | none / navigates |
| Recipes | `recipe_apply` | `name`, `dry_run` (default true), `ignore_warnings` | Applies the recipe as a dependency-aware batch | writes |
| Plater | `plater_objects` | none | Object list rows (OCR) with level, plus geometry and mesh info of the selected object | read only |
| Printer | `printer_status` | none | PrusaLink: state, temperatures, Z, speed, fans, job progress, remaining time, file | none (network) |

**Added in 1.12.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Comparison | `compare_variants` | `variants` {name: {key: value}}, `baseline`, `power_w`?, `price_kwh`? | Slices each variant; time, weight, cost, energy and electricity cost, deltas in % vs. baseline; originals restored | writes, slices |
| Screenshot | `screenshot` | `view` (3d / preview / window / current), `max_width` | PNG image of PrusaSlicer, captured in the background | switches view |
| Printer | `printer_files` | `path` | Files on the printer storage (USB) | none (network) |
| Printer | `printer_upload` | `file`? (newest export), `start`, `confirm` | Uploads G-code, optionally starts the print; without `confirm` only reports | none (network) |
| Printer | `printer_control` | `action` (start / pause / resume / stop / delete), `file`?, `confirm` | Job and file control; without `confirm` nothing happens | none (network) |
| G-code | `gcode_postprocess` | `actions`, `file`?, `output`? | Pause (M601), filament change (M600) or temperature change before a layer or above a height; writes `_pp.gcode` | reads printer G-code fields |

**Added in 1.13.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Printer | `printer_wait` | `until` (change / finished), `timeout_s` (max 1800), `interval_s` | Polls PrusaLink until the state changes or the job ends; states seen, progress, final status | none (network) |
| Backup | `project_backup` | `save_first`, `confirm`, `note` | Copies the saved .3mf to `backups/` with a timestamp and saves a settings snapshot; saving first only with `confirm` | reads, optional save |
| Backup | `backup_list` | none | Backups, newest first | none |
| Self-check | `self_check` | `write_test` | Tests every GUI assumption and reports pass / fail per item | navigates |
| Feedback | `print_feedback_save` | `rating`, `adhesion`, `strength`, `surface` (1-5), `issues`, `notes`, `recipe` | Appends a print result with presets and 10 key settings to `print_feedback.jsonl` | navigates |
| Feedback | `print_feedback_list` | `query`, `limit` | Saved results, newest first, text filter | none |
| Feedback | `print_feedback_insights` | `filament, printer` | What the saved ratings show: mean, weakest area, repeated issues, better / worse setting values, trend, warning | none |

**Added in 1.14.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Geometry | `mesh_analysis` | none | Size, volume, surface, bed contact, overhangs vs. the support threshold, support volume estimate, stability, open edges, hints | reads support threshold |
| Geometry | `orientation_suggest` | `index`, `apply`, `confirm` | Ranks 7 orientations; optional rotation of a single object via Rotate (relative) | only with apply |
| Object settings | `object_settings` | `file`? | Per-object, per-part and per-layer-range overrides with the global value | none |

**Added in 1.15.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Object settings | `object_overrides` | `object_index`? | Live per-object overrides (incl. unsaved) and object list rows with level and kind | selection only |
| Object settings | `object_setting_set` | `object_index`, `key`, `value`, `dry_run` | Changes an existing override, verified by read-back | writes |
| Object settings | `object_setting_remove` | `object_index`, `key`, `confirm` | Removes an override (object uses the global value again); needs `confirm` | writes |

**Added in 1.16.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Printer | `printer_camera` | `max_width` | One frame of the printer camera (Buddy3D, RTSP) as PNG, \~3 s, also saved as `screenshots/camera.png`; read only | no |

**Added in 1.17.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| G-code | `gcode_risk_report` | `file`?, `max_flow`? | Risk check of an exported ASCII G-code before printing: flow, machine limits, warping, bridges, layer time; findings with severity, layer, Z, line, evidence, advice | no |

**Added in 1.18.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Settings | `reset_setting` | `key`, `tab`?, `dry_run` | One setting back to the saved preset value with PrusaSlicer's own back arrow; before / after / ok | writes |

**Added in 1.19.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Plater | `object_transform` | `index`?, `position`?, `scale`?, `size`?, `confirm` | Move (X / Y), scale (%) or resize (mm) an object via Object manipulation; every axis read back | writes |

**Added in 1.21.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| G-code | `gcode_toolpath_metrics` | `file`? | Per feature: path length, nominal time and share, filament m / mm³ / g, moves; totals next to PrusaSlicer's estimate | no |

**Added in 1.23.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Status | `prusaslicer_start` | `wait_s` | If PrusaSlicer runs: only its status. If not: starts it without a project and waits for the window; startup dialogs reported | starts the program |

**Added in 1.26.0 to 1.39.0**

| Group | Tool | Parameters | What it does | Touches GUI |
| --- | --- | --- | --- | --- |
| Diagnosis | `diagnose_print` | `defect`, `read_live` | 13 defects: causes in order, settings with current and proposed value (active filament overrides first), manual checks, `proposed_batch`; never applies anything | reads values, view restored |
| Profiles | `ini_profile` | `name`, `base`, `overrides`, `snapshot`, `validate` | Complete `.ini` in `profiles/` from an export / `.3mf` / `.ini` plus converted changes; read back by `prusa-slicer-console` | no |
| Profiles | `ini_profile_list` | none | Generated `.ini` files, newest first | no |
| G-code | `inspect_print_file` | `file` | Presets, key settings, estimates, objects, thumbnails of a `.gcode` / `.3mf`, plus the risk check of exactly this file version | no |
| Filament | `filament_search` | `query`, `material`, `vendor`, `variant`, `limit` | PrusaSlicer's vendor bundles (inheritance resolved) and user filament presets | no |
| Files without the GUI | `slice_file` | `model`, `config`, `overrides`, `copies`, `scale`, `rotate_z`, `wait_s` | Headless CLI slice, temporary data folder, no post-process scripts, ASCII, output in `slices/` | no (own process) |
| Files without the GUI | `slice_file_status` | `job` | State of CLI slicing jobs | no |
| Files without the GUI | `plate_build` | `models, config, overrides, spacing, name, export, wait_s` | Several models and copies packed on the bed by the MCP, written as a project 3MF with the complete config; optional headless slice with the positions kept | no (own process) |
| Files without the GUI | `plate_fill` | `model, config, overrides, spacing, max_copies, slice, wait_s` | Copies per plate and time / filament per part against a single print | no (new files in slices/) |
| Printables | `printables_search` | `query, limit, ordering, free_only, include_nsfw` | Search Printables.com: name, link, author, likes, downloads, makes, rating, license, category, tags, image, paid / club flag | no (network) |
| Printables | `printables_model` | `model` | Details by id or link: text, files with size, print data, license, images | no (network) |
| Printables | `printables_download` | `model, files, confirm` | Files of a free model into downloads/printables/; plan first, confirm=true only after the user's OK | no (writes files) |
| Printer | `print_preflight` | `file` | Checks before printing: printer idle, filament and nozzle on the printer match the file, risk report of this file version without high findings; each check pass / warn / block / unknown | no (read-only network) |
| Recommendation | `profile_recommend` | `purpose, material, variant, read_live, level, load` | Purpose to material (your presets first, system profiles for the printer variant), print preset family, key settings with reasons; marks what already fits; proposal only | reads values, view restored |
| G-code | `gcode_verify` | `expected, file` | Are these settings (GUI notation) really in the G-code's config block: matched, mismatches, missing, skipped | no |
| G-code | `gcode_layer_image` | `layer, z, file, width, below` | One layer drawn from the toolpaths in PrusaSlicer's preview colours, layer below in grey, mm per feature (PNG) | no |
| Mesh | `printability_check` | `file, nozzle, step` | Thin walls (< nozzle high, < 2 x nozzle medium) and small islands from mesh cuts, with Z range, place and area | no (reads the saved .3mf) |
| Files without the GUI | `layer_ranges_project` | `ranges, layer_heights, object_index, source, name, slice` | Height ranges and / or a layer height profile written into a new copy of the project .3mf; optional headless slice checks the heights | no (writes a copy in slices/) |
| Files without the GUI | `project_edit` | `paint, settings, object_settings, object_index, source, name, resolution, slice` | Painted supports / seam / fuzzy skin, project settings and per-object settings in a new copy of the project .3mf | no (writes a copy in slices/) |
| Files without the GUI | `model_image` | `file, view, object_index, width, paint` | Picture of an .stl / .3mf with painted areas in colour | no (writes a PNG in previews/) |
| Files without the GUI | `model_cut` | `file, axis, positions, parts, object_index, pins, pin_diameter, pin_depth, plate, config` | Cut a model into closed parts, optional pin holes | no (new files in models/) |
| Files without the GUI | `model_split` | `file, object_index, plate, config` | Unconnected bodies as separate STL files | no (new files in models/) |
| Spools | `spool_save`, `spool_list`, `spool_check`, `spool_use` | see README | Remaining filament per spool, enough for a print, booking on request | spools.json only |
| Calibration | `calibration_build`, `calibration_read` | see README | Test G-code for max flow, temperature, pressure advance, flow, retraction, shrinkage, ironing; result as settings | no (new files in calibration/) |
| Calibration | `calibration_cycle` | `action, level, config, filament, test, start, end, step, like` | Guided calibration, one session per filament and nozzle | no (new files in calibration/) |
| Calibration | `calibration_result` | `z, tile, test, filament, values, file` | Reading of the printed test of the session | no (session file) |
| Calibration | `calibration_finish` | `name, base, confirm, filament, spool` | Before / after, new filament preset, control print | yes: one new file in PrusaSlicer's filament folder, confirm needed |
| Calibration | `calibration_report` | `filament` | Markdown report of a session | no (new file in calibration/reports/) |
| Calibration | `patuner_results` | `hours, apply, filament` | Pressure advance and max flow from a local PrusaPATuner | session file only, with apply |
| Planning | `series_plan` | see README | Plates, start times, deadline, filament for a series | no |
| Windows | `project_open`, `prusaslicer_window` | `file, confirm` / `project, pid` | Project copy in a new window, choice of the window | opens a program window, confirm needed |
| Presets | `filament_preset_create` | `name, base, changes, notes, confirm` | New filament preset as a full copy with changes | yes: one new file in PrusaSlicer's filament folder, confirm needed |
| G-code | `print_cost` | `file, power_w, price_kwh` | Filament + electricity of one print; price default PRICE\_KWH (0.339 EUR / kWh incl. VAT) in the script | no |

**Value conventions:** values are written as the GUI shows them, for example `100%`, `0.2`, `Gyroid`, `on` / `off`. Comparison is unit-aware: `100%` equals `100`, `0.2` equals `0.20`, but `5%` does not equal `5mm`. Per-extruder keys work with or without index (`retract_length` and `retract_length[0]`).

**Field kinds handled:** text fields, editable dropdowns (for example fill density), owner-drawn checkboxes, custom choice lists (for example fill pattern), preset lists and menu commands. Multi-line fields (custom G-code, notes) are read as a 5-line preview and never written.

**Example result of `set_setting`:**

```json
{"key": "top_fill_pattern", "type": "choice", "page": "Infill", "before": "Monotonic Lines",
 "requested": "Concentric", "after": "Concentric", "ok": true, "modified": true, "method": "list"}
```

A command-line front end (`--cli status | pages | page | get | set | explain | search | menu | run | index | where | presets | preset`) offers the same functions for tests without the Claude app.

## 3. Architecture

The server is one Python process per Claude app session, launched over stdio. Each tool call opens a short-lived `Slicer` session against the running PrusaSlicer process, because PrusaSlicer destroys and recreates its page controls on every page switch, so window handles cannot be cached between calls.

Calls flow top down through one lock and one session; the session consults the manual and the index, and uses OCR only for custom-drawn lists.

**Request flow of `set_setting`**

1. The Claude app sends the tool call over stdio. FastMCP calls the tool function, which is wrapped by `graceful()`: it takes the global GUI lock and turns every exception into a result object.
2. `Slicer()` finds the PrusaSlicer main window (class `wxWindowNR`, title contains `PrusaSlicer-`), and restores it without focus if it is minimized.
3. `locate(key)` finds the control: visible now, else the manual says there is no field (immediate answer), else the index gives tab and page, else a one-time search of all pages corrects the index.
4. `set()` reads the current value, refuses greyed-out or multi-line fields, returns early for `dry_run` or an unchanged value.
5. `write()` runs the dialog guard, applies the input method for the field kind, runs the guard again.
6. The field is located again (handles may change after a write), read back, and compared. The result includes the unsaved-changes flag from the window title.

**Code map** (`slicemate_mcp.py`, top to bottom)

| # | Layer | Main names | Responsibility |
| --- | --- | --- | --- |
| 1 | Manual helpers | `manual`, `manual_entry`, `suggest_keys`, `search_manual` | Offline reference lookups, no GUI |
| 2 | Win32 declarations | `user32`, `gdi32`, `kernel32` argtypes | 64-bit-safe ctypes signatures, DPI awareness |
| 3 | Window helpers | `text`, `rect`, `shown`, `is_enabled`, `children`, `click`, `key`, `wheel`, `capture`, `capture_fit`, `png_bytes` | Reading windows, posting input, images and PNG encoding |
| 4 | OCR | `ocr_lines` (with `fix_selection`), `norm`, `similar` | Windows OCR on window images, highlighted rows, fuzzy matching |
| 5 | Remote memory | `Remote` | Scratch buffer inside PrusaSlicer for cross-process messages |
| 6 | Session | `Slicer` | Fields, tabs, pages, GUI mode, index, locate, read, guard, lists, write, get/set, slicing, snapshots, batches, per-object overrides, mesh / orientation, backups, self-check, feedback, screenshot, variant comparison, Plater objects, recipes, preset changes, reset to preset, object transform, presets, menu |
| 7 | PrusaLink | `link_status`, `link_files`, `link_upload`, `link_control`, `link_wait`, `prusalink_request`, `read_credential` | Printer status, files, upload and control over the local network; password from the Credential Manager; camera frame via ffmpeg (camera\_url, find\_ffmpeg, ffmpeg\_frame, camera\_snapshot) |
| 8 | G-code post-processing | `gcode_layers`, `gcode_postprocess` | Pause / filament change / temperature at a layer or height in ASCII G-code; risk report (ascii\_gcode, gcode\_config, gcode\_moves, six rule classes, gcode\_risk\_report); toolpath metrics (\_scan\_gcode, gcode\_estimates, MetricsCollector, gcode\_toolpath\_metrics) |
| 9 | Mesh (pure Python) | `read_3mf`, `mesh_stats`, `suggest_orientation`, `object_settings_3mf` | Geometry and per-object settings from the saved .3mf |
| 10 | MCP server | `build_server`, `graceful`, `_link` | 53 tool definitions, locking, error mapping |
| 11 | CLI | `cli` | Same functions from the command line |

Every function and class has a docstring (229 in the server, 39 in the test suite); the header of `slicemate_mcp.py` repeats this map with the order of the `Slicer` sections.

**Concurrency:** a process-wide re-entrant lock (`GUI_LOCK`) serializes all GUI work, so two tool calls can never interleave inputs. OCR runs on one persistent worker thread with its own event loop, because the MCP server's asyncio loop is already running in the main thread.

**State:** the only persistent state is `settings_index.json`. Everything else is read fresh from PrusaSlicer on each call, which is why the tool stays correct when the user works in PrusaSlicer between calls.

## 4. Implementation

Each GUI task is solved with a background-only Win32 technique; none of them moves the real mouse or needs keyboard focus.

### 4.1 Mapping fields to setting keys

Every PrusaSlicer field tooltip ends with `parameter name : <key>`. The tooltip texts live in PrusaSlicer's address space, so the server:

1. finds all `tooltips_class32` windows of the process;
2. allocates a 16 KB scratch block inside PrusaSlicer (`OpenProcess` + `VirtualAllocEx`);
3. enumerates the tools with `TTM_ENUMTOOLSW` into a 72-byte `TOOLINFOW` (64-bit layout: `uId` = control handle at offset 16, `lpszText` at offset 48);
4. fetches each text with `TTM_GETTEXTW` and matches `parameter name\s*:\s*(\S+)`.

Only controls that are visible with a real size count, because hidden tabs keep zero-size windows. When a key has several controls, the priority is Edit (text) > Button (checkbox) > `wxWindowNR` (choice).

### 4.2 Tabs and pages

| Element | Found by | Operated by |
| --- | --- | --- |
| Main tabs | Child windows titled `panel` of the top bar window `control`, sorted by x: Plater, Print, Filament, Printer | Posted `WM_LBUTTONDOWN` / `UP` at the client centre |
| Page tree | Visible `SysTreeView32` of the shown tab | `TVM_GETNEXTITEM` (breadth first) + `TVM_GETITEMW` via remote `TVITEMW` (56 bytes) |
| Page selection | Page name (case-insensitive) | `TVM_SELECTITEM` with `TVGN_CARET` (9); PrusaSlicer builds the fields only now |

### 4.3 Writing by field kind

| Kind | Control | Read | Write | Notes |
| --- | --- | --- | --- | --- |
| Text | `Edit` | `WM_GETTEXT` | `WM_SETTEXT`, then posted Enter (`WM_KEYDOWN`, `WM_CHAR`, `WM_KEYUP`) | Tab does not commit; Enter does |
| Editable dropdown | `Edit` inside a combo | `WM_GETTEXT` | As text; Enter opens the list, which is closed by a click on the arrow button (client x = width - 20) | Escape is ignored in the background |
| Checkbox | `Button`, owner-drawn | Image of the control: orange pixel share > 35 % means on (off \~15 %, on \~58 %) | `BM_CLICK` | `BM_GETCHECK` always returns 0 here |
| Choice | `wxWindowNR` (custom combo) | `WM_GETTEXT` | Open list, OCR, click the entry once; mouse-wheel stepping only as fallback | Stepping would pass intermediate values that can trigger dialogs |
| Multi-line | `Edit` with `ES_MULTILINE` | 5-line preview + line count | Refused | Enter would insert a line break |

### 4.4 OCR for lists

Preset lists and choice lists are custom-drawn, so their entries are not readable as window text. The server:

- captures the popup with `PrintWindow(PW_RENDERFULLCONTENT)` into a 32-bit DIB, which works behind other windows and on any monitor;
- upscales 2x with `StretchBlt` HALFTONE when the window's DPI is below 144;
- runs `Windows.Media.Ocr` (local, built into Windows) on one persistent worker thread with a cached engine;
- merges OCR segments on the same row (OCR splits names at underscores and wide gaps);
- scrolls with posted `WM_MOUSEWHEEL` until the visible entries stop changing.

Matching uses `norm()` (lower case, alphanumerics only, `(modified)` removed, o→0 and i/l→1 folded) and `similar()` (difflib ratio; a full-name match wins; a partial name inside a longer entry is capped at 0.97). Candidates within 0.02 of the best, with no exact match (≥ 0.99), are reported as ambiguous instead of guessed.

The popup belonging to a combo is identified by position (directly below or above, same left edge, ±12 px), because PrusaSlicer reuses popup windows.

### 4.5 Presets

The preset field is the widest text-bearing `wxWindowNR` above the page tree. Its minimum width scales with DPI (260 px at 144 DPI, about 390 px at 216 DPI). Selection: open the list, walk it once to score every entry, refuse ambiguity, scroll the match into view, click it, then wait 1.5 s and check for dialogs (for example, unsaved changes). Success means the field text matches the chosen entry at ≥ 0.9 similarity.

### 4.6 Menu bar

`GetMenu` / `GetMenuItemCount` / `GetMenuStringW` / `GetSubMenu` / `GetMenuItemID` / `GetMenuState` read the menu tree into paths like `File/Export/Export G-code...`, with accelerators and LTR marks removed. Commands are sent as `PostMessage(WM_COMMAND, id)` to the main window, so no menu is opened on screen. Path matching is fuzzy on the last path parts (score ≥ 0.85).

Since 1.19.0, `menu_items()` first sends `WM_INITMENUPOPUP` for each top-level menu. wx enables and disables items (Undo, Redo, Paste) only when a menu opens, so without it `GetMenuState` reported stale states, for example Undo as disabled. No menu is shown.

### 4.7 Multi-monitor and DPI

- The process is per-monitor DPI aware v2 (`SetProcessDpiAwarenessContext(-4)`), so all rectangles are physical pixels on every monitor.
- Screen coordinates in `WM_MOUSEWHEEL` are masked to 16 bits, so negative coordinates (a monitor left of or above the primary) work.
- A minimized PrusaSlicer is restored with `ShowWindow(SW_SHOWNOACTIVATE)`, because minimized windows are not drawn and cannot be captured.

### 4.8 Settings index and locate

`locate()` tries, in order: the field visible now; the manual's `gui_access` (no field exists: answered at once with how to reach it); the index entry (switch tab, select page); a full search of all pages, which corrects the index with `_remember()`. Unknown keys get difflib suggestions from the manual ("Did you mean fill\_density?").

### 4.9 Slicing and slice results

The Plater sidebar holds plain `Static` texts, so results are read with `WM_GETTEXT`; no OCR is needed.

1. Find the action button right of the 3D canvas: `Slice now` before slicing, `Export G-code` once the slice is valid.
2. Post `BM_CLICK` to `Slice now`; poll every 0.5 s until the button text changes (default timeout 300 s), with the dialog guard on every poll.
3. Read the "Sliced Info" block: a label `Static` and its value `Static` share the same height (±6 px). Multi-line pairs are split by line, e.g. "Estimated printing time: / normal mode / stealth mode" with "25m / 29m".
4. Normalize: `filament_m`, `filament_mm3`, `filament_g` and `filament_g_incl_spool` (from "8.63 (163.63)"), `cost`, and `time.normal` / `time.stealth` as text and seconds (`duration_s` parses "1d 2h 5m 10s").
5. If no weight is shown, it is computed as volume × `filament_density`.

Slicing does not change the project. A plate with a slicing error keeps `Slice now`, which is reported as a timeout, because the error itself is drawn in the 3D canvas and cannot be read.

Since 1.24.3, `slice()` waits for the 'Sliced Info' box itself instead of a fixed 0.8 s after the button changes. The button turns into 'Export G-code' when slicing ends, but the box is filled only after the G-code export step (time estimates). On a heavy plate (486k facets with supports, 2026-11-28) that took longer, so a valid slice was reported as missing. The box is now polled every 0.5 s for at most 120 s, with the dialog guard on every round.

### 4.10 Snapshots

`capture_all()` walks all pages of the three settings tabs (about 30 s for 361 settings), reads every field with `read(full=True)` and stores tab, page, type, value and enabled state, plus the three preset names. The user's view is restored afterwards.

- **Save:** written atomically to `snapshots/<name>.json` with project name, PrusaSlicer version, timestamp and note.
- **Diff:** compares two captures key by key with the unit-aware `same()`; preset changes are listed separately.
- **Restore:** captures the live state, computes the diff and writes only the differing values through the batch writer (4.11). It refuses when a different preset is selected, because switching presets would discard unsaved changes; multi-line fields are listed as skipped.

**Fast captures (since 1.22.0).** A page whose tree label is not orange holds exactly the saved preset's values, so `capture_all()` reuses them from `preset_cache.json` and reads only orange pages live. The cache key per tab is the preset identity: preset name, modification time of the user preset .ini and of the vendor bundles, the other two tabs' preset names (field visibility can depend on them), PrusaSlicer version and GUI mode. Any change gives a new key, and the page is read live and stored again.

- A "(modified)" preset with no orange label detected is read completely (`plan_pages`), and nothing is cached.
- Used by `snapshot_save`, `snapshot_diff`, `snapshot_restore` and `project_backup`; `full=true` reads every page. Each capture reports pages read vs. cached and its duration.
- Measured on the PC: full capture 33.7 s, cached 10.8 s, identical values; a changed `fill_angle` (orange page) was detected.

The original backlog idea, taking unchanged pages from the last snapshot, would have been wrong: an orange label means "differs from the saved preset", not "changed since the last snapshot".

### 4.11 Dependency-aware batches

`plan_batch()` orders a batch before anything is written:

1. **Depth:** a key's depth is the longest chain of `controlled_by` links to other keys in the same batch (from the manual), so controllers come first.
2. **Navigation:** within a depth, keys are sorted by tab and page order from the index.
3. **Dialog simulation:** the batch is simulated step by step against the current values of the involved keys. Five rules mirror PrusaSlicer's warning dialogs: Infill at 100 %, Spiral Vase, Support Generator, Firmware Retraction, layer height 0. If a step would trigger one, that key moves later; if it still triggers as the last step, the batch is refused with `warnings` and nothing is written.

`apply_batch()` then writes in plan order. Exception: when a controller is switched off or to zero (`ironing=off`, `perimeters=0`), its dependents in the batch are written first, while they are still editable. In a dry run, a field that is greyed out now but enabled by an earlier batch item is reported with that note instead of an error.

### 4.12 Preset changes

PrusaSlicer 2.9 paints two icons left of every field directly onto the page, so they are not windows. The server captures the main window once per page and measures the orange pixel share in two zones left of each field, scaled by DPI:

| Icon | Zone (at 96 DPI) | Orange means | Neutral state |
| --- | --- | --- | --- |
| Back arrow | field left -24 to -2 px | Differs from the last saved preset | White bullet |
| Open lock | field left -48 to -26 px | Differs from the system (vendor) preset | Grey closed lock |

A share above 0.08 counts as orange; unchanged fields measure 0.00, changed ones 0.15 to 0.24. To save time, page names in the tree are checked first (`TVM_GETITEMRECT` + `ClientToScreen`): PrusaSlicer draws pages with changes in orange, and only those are opened. Checking all pages of the print tab found the same four changes as checking the two orange pages.

### 4.13 GUI mode

The mode button is the second panel from the right in the top bar; its label ("Expert mode") is read by OCR. A click opens a standard Win32 popup menu (`#32768`): Beginner, Normal, Expert, with separators. The server posts Down once per step and then Enter to the menu window, or Escape to close it, and verifies the new label. `locate()` switches up when a setting's manual `mode` is higher than the current one, and `get` / `set` switch back afterwards; the result carries a `mode_note`.

### 4.14 Recipes

`recipes/<name>.json` holds a name, description, source and `settings` {key: value}. Keys are checked against the manual when saving. `recipe_save(from_snapshot=...)` turns "everything changed since snapshot X" into a recipe. `recipe_apply` runs the batch writer (4.11), with dry run as the default. The folder ships with `strong-part`, an example for a load-bearing part.

### 4.15 Plater objects

The object list is a custom-drawn `wxDataView`, so rows are read by OCR. A row's level is taken from its left edge: rows indented by 10 logical px or more are parts, modifiers, painted regions or settings. The selected object's values are plain sidebar texts: "Object manipulation" rows (three `Edit` fields per row: position, rotation, scale, size) and the "Info" box (size, volume, facets, mesh status). Selection is not changed.

### 4.16 Printer status (PrusaLink)

`printer_status` calls the printer's local PrusaLink API v1 (`/api/v1/status`, `/api/v1/job`) with `urllib`. Credentials come from `prusalink.json`, which the user creates: digest auth (user `maker` + password from the printer's Settings > Network > PrusaLink) or an API key. It does not need PrusaSlicer and is read only. Without the file it returns `configured: false` with setup instructions.

### 4.17 Variant comparison

`compare_variants` reads the original value of every setting any variant touches, slices the baseline, then for each variant writes the originals plus that variant's changes as one batch (4.11) and slices (4.9). A `finally` block writes all originals back, even after an error, and the result reports `restored` and `modified`. With `power_w` and `price_kwh`, energy = power × print time and electricity cost are added, and every row shows deltas in % against the baseline. Example on the OpenPrintTag ring (3 variants, 76 s): 4 walls at 100 % 25 min / 8.62 g, 5 walls with 20 % Gyroid 24 min / 8.40 g (-4 % / -2.6 %).

### 4.18 Screenshots

`capture_fit()` renders the window with `PrintWindow(PW_RENDERFULLCONTENT)`, which also captures the OpenGL 3D canvas behind other windows, and scales it down with GDI `StretchBlt` (HALFTONE) to `max_width`. A small built-in PNG encoder (zlib) avoids Pillow. Views: `3d` and `preview` use the menu commands Window/3D and Window/Preview (the preview slices first if needed). The tool returns an MCP image plus a JSON line, and saves `screenshots/<view>.png`.

### 4.19 Printer upload and control

All calls go through `prusalink_request()` (digest auth from the Credential Manager, or API key) to the PrusaLink API v1 as specified in Prusa's OpenAPI file: `GET /api/v1/storage` finds the writable storage (CORE One: `usb`); `PUT /api/v1/files/{storage}/{name}` uploads with `Print-After-Upload: ?0/?1` and `Overwrite: ?1`; `POST` / `DELETE` on a file starts or deletes it; `PUT /api/v1/job/{id}/pause|resume` and `DELETE /api/v1/job/{id}` control the job. Without `confirm=true`, upload and control only return what would happen. `file=None` takes the newest `.bgcode` / `.gcode` from PrusaSlicer's last export folder (`last_output_path` in `PrusaSlicer.ini`), merged since 1.24.1 with the folders listed under gcode\_folders in prusalink.json, searched recursively, because the ini value can be stale. Tested against a simulated PrusaLink on localhost. On the real CORE One+ (PrusaLink 2.1.2, API 2.0.0, firmware 8.0.2), status, storage ("usb") and file listing (84 files) work with digest auth from the Credential Manager; upload (HTTP 201, no start) and delete (HTTP 204) were verified with a harmless test file. A delete right after an upload returns 409 "File is busy" while the printer shows the file's print preview; it works once the preview is closed on the display. Pause, resume and stop are not tested yet, because they need a running print. This firmware reports no chamber temperature.

**Control gate (since 1.20.0).** Every printer action passes `control_gate()` first:

1. **Switch:** `"printer_control": true` in `prusalink.json`. Missing or false refuses the action before any request; `printer_control` does not even ask the printer for its status.
2. **confirm=true**, sent by Claude only after the user's OK.
3. **One-time code** (unless `"control_code": false`): 6 digits from `secrets`, shown only as a Windows notification (`show_notification()`: built-in Windows PowerShell 5.1 toast with the PowerShell AppUserModelID, texts in environment variables, `CREATE_NO_WINDOW`, no focus) and never returned to Claude. The user types the code into the chat.

A code is bound to a fingerprint: file path, size, modification time and start flag for an upload; action, file and job id for control. It is valid 5 minutes, used once, and void after 3 wrong tries. Codes live in the server process memory, so a restart voids them. The CLI is treated as trusted (a person at the terminal): switch and `--confirm`, no code.

**Notification switches (1.24.2).** A code is useless if the toast cannot appear, and PowerShell's `Show()` exits with 0 even then (T1: notifications were off, the first code was invisible). Before a code exists, `notifications_state()` reads three HKCU DWORDs (missing = Windows default, on):

| Switch | Registry value | Off when |
| --- | --- | --- |
| Settings > System > Notifications | `Software\Microsoft\Windows\CurrentVersion\PushNotifications` `ToastEnabled` | 0 |
| Group policy "Turn off toast notifications" | `Software\Policies\Microsoft\Windows\CurrentVersion\PushNotifications` `NoToastApplicationNotification` | 1 |
| Windows PowerShell (the sender) | `...\Notifications\Settings\{1AC14E77-...}\WindowsPowerShell\v1.0\powershell.exe` `Enabled` | 0 |

When one is off, no code is created and the answer names the switch. A failing PowerShell call withdraws the code. Do not disturb cannot be read from the registry; the toast then still lands in the notification centre (Win+N), which the note says.

**Uploads (since 1.24.0).** A 5.1 MB file failed with the old fixed 120 s timeout. PrusaSlicer's own upload of the same file took about 3 min (\~29 KB/s), and urllib's digest auth sends the body twice (first without auth, then again after the 401).

- **Timeout** = 60 s + 2 x size / 15 KB/s, at most 1200 s (`upload_timeout_s`): 746 s for 5.1 MB.
- **Background:** files over 1 MB upload in a thread. The call returns at once (`uploading: true`), so the Claude bridge limit of \~140 s never cuts it, and `printer_upload_status` shows uploading / done / failed with duration, KB/s and HTTP status.
- **On an error** the printer's file list is checked: a timeout after the data arrived counts as done.
- The CLI stays synchronous with the long timeout. Still open: avoiding the double send (own digest header).

### 4.20 G-code post-processing

`gcode_postprocess()` finds PrusaSlicer's layer markers (`;LAYER_CHANGE`, `;Z:`, `;HEIGHT:`) and inserts the action right after the markers of the target layer, i.e. before that layer is printed. A `z` target picks the first layer whose top is above z, so the part is complete up to that height (magnet or nut pockets). The pause and filament-change commands come from the printer profile (`pause_print_gcode`, `color_change_gcode`, default `M601` / `M600`), with an `M117` message; temperature uses `M104` or `M140`. The output is `<name>_pp.gcode`; the original is never changed. Binary `.bgcode` is refused with the two options: export ASCII G-code, or approve a converter library (Prusa publishes no official Python package).

### 4.21 Print monitoring

`link_wait()` polls `GET /api/v1/status` every `interval_s` (default 15 s) and returns when the state differs from the first reading (`until="change"`), or when the job ends (`until="finished"`: FINISHED, STOPPED, ERROR or ATTENTION; ERROR and ATTENTION set `problem: true`), or at the timeout with "still running". An MCP call can't push messages, so longer prints are watched by calling it again, or by a scheduled task.

### 4.22 Project backups

The open project's file is found in PrusaSlicer.ini under `[recent_projects]`, matched by the window title, so no file dialog is needed. `project_backup` copies that .3mf to `backups/<name>_<YYYYmmdd-HHMMSS>.3mf` and saves a settings snapshot (4.10). The .3mf is the last saved state; unsaved values are only in the snapshot, and the result says so. `save_first=True` runs File/Save Project, which overwrites the .3mf and therefore needs `confirm=true`. Backups are opened by the user via File > Open Project, not automatically.

### 4.23 Self-check

`self_check` runs about 18 read-only checks:

- version vs. manual, and an index for this version;
- 4 top bar tabs;
- per settings tab: page tree, field tooltips (one key read) and preset field;
- checkbox image detection and a choice field;
- menu bar, GUI mode OCR, Windows OCR, slice button, and that no dialog is open.

It returns pass / fail with details and advice. `write_test=True` adds one reversible write round trip (`fill_angle`). The user's view is restored.

### 4.24 Print feedback store

`print_feedback_save` validates the 1-5 ratings and appends one JSON line to `print_feedback.jsonl`: date, project, ratings, issues, notes, recipe, the three preset names, and 10 key settings read live (layer height, perimeters, top / bottom layers, infill density and pattern, nozzle and bed temperature, supports, brim width). `print_feedback_list` filters by any text, so results can be compared per material, project or issue before recommending settings.

### 4.25 Mesh analysis

`read_3mf()` opens the saved project with `zipfile` and `xml.etree`: meshes from `3D/3dmodel.model` (including `<components>` in other model files), placed by the build item's 4×3 transform. Volumes typed as modifier, support blocker or enforcer in `Slic3r_PE_model.config` are left out. `mesh_stats()` then computes, per object:

- bounding box and surface area;
- volume from signed tetrahedra, and the center-of-mass height;
- bed contact: downward faces within 0.05 mm of the lowest point;
- overhangs: downward faces flatter than the support threshold (read from `support_material_threshold`, 45° if automatic);
- a support volume estimate: projected overhang area × height above the bed;
- stability: center-of-mass height divided by the square root of the bed contact area;
- open or non-manifold edges: edge use count ≠ 2.

On the OpenPrintTag ring it reports 7489.5 mm³ and 93.2 × 93.2 × 16.25 mm, identical to PrusaSlicer's Info box, in 2.8 s for 9126 triangles. If the project has unsaved changes, the result notes that it shows the last saved geometry.

### 4.26 Orientation suggestion

Candidates are the current orientation, the six axis faces down (X ±90, X 180, Y ±90) and "largest flat face down" (triangle areas summed per rounded normal). Each is rotated, dropped onto the bed and measured with `mesh_stats()`. Score = 0.6 × support volume + 0.25 × height + 0.15 × (1 − bed contact), each normalized to the largest candidate; duplicates are merged. `apply=true` with `confirm=true` writes the best X and Y angles into PrusaSlicer's "Rotate (relative)" fields (WM\_SETTEXT + Enter, X first, then Y, i.e. R = Ry·Rx). It then checks the new world height against the prediction. This only works on single-object plates with a saved project, and is undone with Ctrl+Z.

**Fix 1.31.3 (found by T2).** The 'largest flat face down' candidate rotates X(a) then Y(b) so that the face normal n points down. The code used a = atan2(ny, -nz) and flipped b, which left a 45 deg tilted face standing on its edge (300 mm2 face down, 20 mm high). Correct: a = atan2(-ny, -nz), then b = atan2(nx, -z') with z' the normal's Z after the X rotation; an offline test checks 100+ directions. T2 on a 30 x 20 x 10 mm box tilted 45 deg (project made by `plate_build`): the best candidate X 135 deg was applied (World size 30 x 20 x 10, Z 5) and Edit > Undo restored the tilt. PrusaSlicer's Info 'Size' line keeps the old value until the object is selected again; the Size \[World\] fields are authoritative.

### 4.27 Per-object settings

`object_settings` reads the `<metadata type="object|volume|range">` entries of `Slic3r_PE_model.config`, skipping internal keys (name, matrix, source\_\*), and pairs each override with the global value from `Slic3r_PE.config` and its manual label. Example: in the pressure advance calibration project, the second tower has perimeters at 100 mm/s (global 150) and external perimeters at 100 mm/s (global 200). Adding new overrides needs PrusaSlicer's selection dialog, which the MCP never operates, so that stays a manual step.

**Live editing (1.15.0).** In the object list, settings groups appear as indented rows named after their category ("Speed", "Infill"...). The MCP reads the rows by OCR and selects a settings row with a posted click, which changes only the selection.

- **Reading selected rows:** a selected row is white text on a grey band, which OCR misses. `_fix_selection()` turns such pixel rows into dark-on-white first.
- **Levels:** taken from fixed indents (object name about 16, child rows about 37 logical px). An expand arrow read as "v" is stripped.
- **Which fields count:** the selected group's overrides appear below "Object Settings to modify", as normal fields with `parameter name` tooltips. Only fields below that header are used. The global quick fields (`fill_density`, `brim`, `support`) at the top of the sidebar share keys with possible overrides.
- **Removing:** each override has an unlabelled remove button at the left of its row.

Tested on the pressure advance project: `perimeter_speed` of tower 2 changed 100 → 90 → 100 with read-back. Removing is implemented with `confirm=true`, but not tested on a real project, because PrusaSlicer's Edit > Undo menu entry is disabled and a removed override could only be restored with a dialog.

**Bug fixed along the way.** When the Plater showed an object's overrides, a global `get_setting` / `set_setting` used to pick the object's field, which carries the same key. Now fields count as "visible" only on a settings tab, so global reads and writes always go to the Print / Filament / Printer tabs.

**Object list fixes (1.31.2, found on a real project during T3).** Three bugs, all in reading the list, none in writing:

| Symptom | Cause | Fix |
| --- | --- | --- |
| 'Layers' and 'Range 0.00-2.00 (mm)' listed as objects 2 and 3 | The row's left edge was the expand arrow or the icon glyph, so every row looked like level 0 | `row_text_left()` takes the first real word; `classify_object_rows()` (pure, offline-tested) gives Layers level 1, a layer range level 2 (with min / max Z), settings of a range level 3 |
| Selected row missing | With focus, PrusaSlicer draws black text on light blue (204, 232, 255), without focus white on grey; the old fix assumed white text and decided per pixel row, so the icon erased the ascenders ('infiii') | One decision per band from its colour, grey levels stretched instead of a hard threshold (checked on a real capture, both looks) |
| `fill_density` override not reported | `field_of()` picked the global quick 'Infill' field at the top of the sidebar, outside the override block | Entries filtered by the block first; header matched as 'settings to modify' (object, part, layer range) |

T3 then passed on the same project: removing the `fill_pattern` override asked for confirmation first, removed only that key (`fill_density` 50 % stayed), and Edit > Undo restored both.

### 4.28 Printer camera

`camera_snapshot()` takes the URL from `prusalink.json` (`camera_rtsp`, else `rtsp://<camera_host>/live`) and accepts only `rtsp://`. A TCP probe on port 554 (3 s) first separates "camera off or RTSP off in the Prusa App" from an ffmpeg problem. `ffmpeg_frame()` then runs ffmpeg once with `-rtsp_transport tcp`, a socket timeout and a hard 15 s limit, and pipes one PNG frame to stdout (scaled down to `max_width`, never up).

- **No shell, no window:** an argument list (the URL never passes cmd.exe) and `CREATE_NO_WINDOW`, so no console window can take the focus.
- **stdin closed:** `-nostdin` + `stdin=DEVNULL`, because the MCP protocol runs on the server's stdin and ffmpeg reads keyboard commands from stdin.
- **Sources limited:** `-protocol_whitelist rtsp,rtp,tcp,udp`, so a wrong config can never make ffmpeg read local files.
- **Finding ffmpeg:** PATH, then `%LOCALAPPDATA%\Microsoft\WinGet\Links`, then the newest `Gyan.FFmpeg*` package folder. The Claude app may have been started before ffmpeg was installed, so its PATH lacks the alias.
- Credentials in a URL are masked (`***@`) in every result and error.

Tested on the CORE One+ Buddy3D camera with ffmpeg 9.1: 640 x 480 frame in 2.9 s. ffmpeg is an external program chosen by the user (winget, 2026-11-28); the server itself still uses only the standard library (`subprocess`, `socket`).

### 4.29 G-code risk report

`gcode_risk_report()` streams the exported file once: `gcode_moves()` yields one `Move` per G0/G1/G2/G3, pure E move or M204, with layer, Z, feature (`;TYPE:`), width, absolute end position and deltas. It handles G90/G91, M82/M83 (absolute E becomes a delta), G92, G28 and arcs (length from the I/J center). The limits come from the `; prusaslicer_config` block at the end of the export (`gcode_config()`, last 1 MB only). Start and end G-code (`;TYPE:Custom`) and wipes are not rated.

| Rule | Fires when | Severity |
| --- | --- | --- |
| `volumetric_flow` | E x filament area x speed / length above the limit + 5 % (moves >= 0.5 mm). Limit: argument, `filament_max_volumetric_speed`, `max_volumetric_speed`, else an MCP fallback per material (reported as such) | high above +25 %, else medium |
| `machine_feedrate` | An axis component above `machine_max_feedrate_x/y/z/e` | low (firmware clamps) |
| `machine_acceleration` | M204 P/S/T/R above `machine_max_acceleration_*` | low |
| `warping` | ABS / ASA / PC / PA / PP / HIPS, `brim_width` 0, first-layer footprint >= 50 mm (skirt left out); a chamber temperature lowers the level by one | high >= 100 mm, else medium |
| `bridges` | Longest bridge line per layer >= 20 mm (anchors included) | high >= 40 mm, else medium |
| `layer_time` | Nominal layer time below `slowdown_below_layer_time` | high below half, else medium |

Each rule is a small class with `feed(move)` and `result()`; a new rule is one class plus one entry in the rules list. Times and speeds are nominal (no acceleration), like PrusaSlicer's cooling estimate.

Tested on the PC: the OpenPrintTag export (1.3 MB, 81 layers) in 0.2 s with no findings (peak flow exactly at the 15 mm3/s profile limit); a 480 MB / 20.7 M-line export in 79 s. A real finding on a 2.9.0 sample: `travel_speed_z = 0` makes PrusaSlicer lift Z at the 150 mm/s travel speed against a 10 mm/s limit. Fixed on the way: the `.bgcode` check of `gcode_postprocess` read the whole file to look at 4 bytes (shared `ascii_gcode()` now).

**Bridges by free span (1.25.0).** PrusaSlicer 2.9 writes internal bridges over sparse infill as `;TYPE:Bridge infill` too, so rating the line length flagged 118.6 mm on the reindeer export. `BridgeRule` now keeps the extrusion segments of the layer below and, for a bridge line at least as long as the warn length, builds a 1 mm occupancy grid of that layer once. The free span is the longest stretch of the line with no occupied cell in its 3 x 3 neighbourhood. A layer whose Z is lower than the previous one starts the next object of a sequential print, so it lies on the bed. Result on the reindeer export: no finding, 2 layers counted in `bridges_supported_layers`, real free spans at most 5.4 mm.

### 4.30 Reset to the saved preset

`reset_setting` locates the field like `get_setting`, then tests its back-arrow zone for orange with the same helper as `preset_changes` (`Slicer.icon_zones`, 96 DPI geometry scaled to the monitor). A grey bullet means the value already equals the saved preset: no click. Otherwise one click is posted at the arrow centre.

- **Click target:** the icons are drawn by the options panel the field sits on, not by a child window. The click goes to the first ancestor of the field whose rectangle contains the arrow centre, in that window's client coordinates; for combo boxes this skips their inner parts.
- **Checks:** dialog guard after the click (a reset can raise the same warnings as typing), value read back, arrow must no longer be orange.
- **Refused:** greyed-out and multi-line (G-code) fields, as for `set_setting`. `dry_run` reports whether the value differs.

In a project the saved preset value can differ from the value stored in the .3mf; the reset always gives the preset's value. Tested on the PC with `fill_angle` (edit) and `top_fill_pattern` (choice list): value restored, arrow grey, unsaved-changes flag back to its start state.

### 4.31 Move, scale and size objects

`object_transform` writes the Object manipulation fields of the selected object: `Position` (mm, object centre), `Scale factors` (%) and `Size [World]` (mm), found as the three edit fields on each label's row (the same layout `selected_object_info` reads). With `index`, the object's row in the object list is selected first (selection only). Each value is typed with `WM_SETTEXT` and committed with Enter, like the rotation in `orientation_suggest`; PrusaSlicer takes one undo snapshot per field.

- **Input rules** (`transform_plan`, testable offline): position X / Y only, since PrusaSlicer keeps objects on the bed and a lower Z would sink and cut them; scale as one number (uniform) or per axis; size per axis; scale and size together are refused.
- **Uniform lock:** a uniform scale writes X; if Y and Z do not follow (lock open), they are written too. Per-axis values with the lock closed end in a clear `ok: false` with the reason.
- **Safety:** `confirm=true` is required, otherwise the tool only shows current and planned values. Dialog guard after each field, every axis read back, `fields_written` = the number of Edit > Undo steps.

Finding: PrusaSlicer keeps the project's unsaved marker after any object change, even when every step is undone back to the start of the undo stack. The live test therefore writes only with `--allow-dirty` or on an already modified project; the value checks stay strict. Tested on the PC: move X +10 mm, scale 110 %, size X +5 mm, each undone with Edit > Undo, all values back to the start.

### 4.32 Toolpath metrics

`gcode_toolpath_metrics` runs a `MetricsCollector` over the same streaming scan as the risk report (`_scan_gcode()`, now shared by both). Each move is booked under its feature (`;TYPE:`); non-extruding moves of the print go to Travel (wipes included) or Retract / unretract, and everything before layer 1 or under `;TYPE:Custom` goes to Start / end G-code. Per row: moves, path length, nominal time (length / feedrate) and its share, and filament as m, mm³ and g (`filament_density`). `gcode_estimates()` reads PrusaSlicer's summary lines at the end of the export, so the totals stand next to PrusaSlicer's own time and weight.

- **Material** counts only extrusion while moving. An unretract (E without motion) refills what the retract took back. Counting it overstated material by 24 % on the first live run, which was the bug fixed here.
- **Time** is nominal, without acceleration: 867 s against PrusaSlicer's 1489 s on the OpenPrintTag export (ratio 0.58). PrusaSlicer's total is the better number; this tool adds the split per feature.
- **T5:** solved in 1.22.1. The CORE One printer profile sets used\_filament\_compensation = 0.95, a multiplier PrusaSlicer applies to its filament statistics (length, volume, weight, cost) while the E values stay unchanged. The metrics now apply it too and keep the raw E as gcode\_e\_m: ratio 0.9997, grams per feature equal to PrusaSlicer's legend. The evidence chain: E in the file equals PrusaSlicer's flow model exactly, the legend was 0.95 x E on every feature, and a sample without compensation matched (its earlier -4 % was a probe that left out the purge line).

### 4.33 Starting PrusaSlicer

`prusaslicer_start` is the only tool that launches PrusaSlicer, an exception to the design rules that the user decided on 2026-11-28. If a main window exists, it returns the status and starts nothing. Otherwise it finds `prusa-slicer.exe` (Program Files, LOCALAPPDATA, PATH) and starts it without arguments, so no project is opened; the user opens the project.

- **Detached:** `DETACHED_PROCESS` + `CREATE_NEW_PROCESS_GROUP`, plus `CREATE_BREAKAWAY_FROM_JOB` when the Claude app's job object allows it (otherwise retried without), so PrusaSlicer outlives the MCP server.
- **Focus:** `STARTUPINFO` asks for `SW_SHOWNOACTIVATE`, but wx may still activate its frame, so the new window can take the focus once.
- **Ready check:** waits for the main window (up to `wait_s`), then 3 s more and reports startup dialogs (tip of the day, configuration update) without answering them.

**Only on demand (1.23.1, user rule).** PrusaSlicer is started only when the current task needs it (settings, slicing, preview, objects). It is never started automatically, never just to check status, and not for tasks that work without it (printer, camera, G-code analysis, manual). The tool description and the "not running" answer say so, and an offline test checks that building the server and listing the tools never calls the start.

Tested: the already-running path (no second process, 5/5) and the real start (T6, 2026-11-28 23:41, PrusaSlicer closed by the user): ready in 8.8 s, one process, no startup dialog, empty session. After a Claude app restart PrusaSlicer was still running although its parent (the old MCP server) was gone.

**Job object (1.31.1).** The Claude app runs its tool processes in a job with kill-on-close, but with silent breakaway: child processes are never tied to that job, so closing the app cannot end PrusaSlicer. `job_info()` reads these flags (`IsProcessInJob`, `QueryInformationJobObject` class 9: `KILL_ON_JOB_CLOSE` 0x2000, `BREAKAWAY_OK` 0x800, `SILENT_BREAKAWAY_OK` 0x1000), and `prusaslicer_start` reports them with `survives_app_restart`. An empty session shows only `PrusaSlicer-2.9.7 based on Slic3r` as title; `status` now reports `project: null` instead of the title.

### 4.34 Print defect diagnosis

`diagnose_print` answers from a curated table `DEFECTS` (13 defects, aliases, causes in order of likelihood). Each cause lists setting changes (key, direction up / down / on / off / set, step) or a manual action. The offline test checks every key against the 2.9.7 manual. This is MCP guidance from common FDM practice, not official Prusa data.

- `match_defect()` takes names, aliases and free text (longest alias wins, then difflib).
- Live values come from `Slicer.read_keys()` (read only, tab and page restored). Retraction and wipe keys are also read on the Filament Overrides page: an active override (not `N/A`) is what PrusaSlicer uses, so it is shown and proposed instead. Found live: FormFutura ePLA overrides retract speed (40 vs. printer 45) and wipe (on vs. off).
- `proposed_batch` holds only the two most likely causes, for `set_settings` after the user's OK; nothing is applied here.
- Without a defect, the newest `print_feedback` entry with issues is used, and earlier prints with the same issue are attached.

### 4.35 .ini profiles

`ini_profile` always writes a complete config, because PrusaSlicer's Import Config and `--load` apply a file over the built-in defaults: a partial file would reset everything else, start G-code included. The base is a config PrusaSlicer wrote itself (export config block, `Metadata/Slic3r_PE.config` of a `.3mf`, or an `.ini`). Changes in GUI notation are converted with the manual's types and choice labels (`on` to `1`, `Rear` to `rear`, `retract_length[1]` to the second list element); text, multi-line and unknown values are reported as skipped, and rounding (`0.70` = `0.7`) is not a change. Validation runs `prusa-slicer-console --datadir <temp> --load x.ini --save y.ini` (headless, no user data): 376 keys read back on the reindeer export, a broken value rejected. Files go to `profiles/`; loading is the user's step.

### 4.36 Print file inspection

`inspect_print_file` reads only the head and tail of an export: the `; generated by` line and thumbnail blocks, the summary lines before the config block (estimates, filament, cost, `max_layer_z`, object names from `objects_info`) and key settings from the config block. A `.3mf` gives settings and objects (no estimates, it is not sliced); `.bgcode` is refused with the reason. `gcode_risk_report` stores its short result per exact file version (path, size, mtime); the inspection and the `printer_upload` confirmation show it, so the user sees whether the file about to be printed was checked.

### 4.37 Filament database

`filament_search` uses PrusaSlicer's own data instead of a separate table: the vendor bundles (`%APPDATA%\PrusaSlicer\vendor\*.ini`, 7,691 `[filament:]` sections in PrusaResearch.ini) and the user's filament presets. `inherits = A; B` is resolved left to right, then the section's own values; sections starting with `*` are templates and hidden. Checked by hand: Prusament PLA @COREONE HF0.4 resolves to 230 C and 24 mm3/s via Prusament PLA @HF0.4. Results are grouped by base name unless a printer variant (`COREONE HF0.4`) is given; parsing is cached per file mtime (0.06 s first call). Costs are stored without currency or VAT and shown as they are.

### 4.38 Slicing files without the GUI

`slice_file` runs `prusa-slicer-console` on an STL / 3MF / OBJ / STEP with a complete `.ini` from `ini_profile`. Three measures isolate it:

| Measure | Why |
| --- | --- |
| `--datadir <temp folder>` | No user preset or PrusaSlicer.ini is read or written, and the GUI's single-instance setting cannot hand the job to the running PrusaSlicer |
| `post_process =` (empty) | A profile may name scripts that run after the export; they never run here |
| `binary_gcode = 0` | The CLI would write binary G-code when the printer supports it; the MCP's G-code tools read ASCII only |

**Shrinkage compensation (2.7.9).** On the command line PrusaSlicer 2.9 does not apply `filament_shrinkage_compensation_xy` / `_z`: `Print::apply` asks for the used extruders before the first objects exist. `shrink_model` therefore scales a temporary copy with PrusaSlicer's formula 100 / (100 - percent): the build items of a 3MF around their own middle (Z from the bed), an STL directly, STEP / OBJ / AMF after conversion to a mesh by PrusaSlicer. The slicer gets 0 %, so that a corrected PrusaSlicer would not compensate twice, and `shrink_restore` writes the real values back into the G-code. The result has `shrinkage` with both percentages.

Output is `slices/<model>_<time>.gcode`, never overwritten; copies (`--duplicate`, arranged), scale and Z rotation are options. A run longer than about 100 s continues in the background (`slice_file_status`). Live test: a 20 mm cube sliced with the reindeer config, the change applied, a planted post-process script did not run, the GUI unchanged.

### 4.39 Plate builder

`plate_build` puts several models and copies on one bed without the GUI and writes a project 3MF. It arranges the parts itself because of what probes of the 2.9.7 CLI showed (temporary folder, 2026-11-28):

| CLI call | Result |
| --- | --- |
| `--merge` with arranging (2 or 3 inputs, any export, with or without `--load`) | crash, exit 0xC0000005 |
| `--merge --dont-arrange` | works, but every object keeps its input position |
| several inputs without `--merge` | processed one by one, the last output wins |
| `--export-3mf` | geometry only, no `Metadata/Slic3r_PE.config` |
| `--duplicate N` on one model | works, copies arranged |

So the MCP reads the meshes (ASCII or binary STL, or the build items of a 3MF, pure Python), moves each model to the origin and packs one bounding box per copy in rows: deepest first, 6 mm gap (PrusaSlicer's default), 2 mm from the bed edge, the block centred, the bed taken from `bed_shape` of the config. Items that do not fit are refused with the reason. `write_plate_3mf()` stores one object per model, one build item per copy and the complete config (from `ini_profile`, with the forced values of 4.38) as `Metadata/Slic3r_PE.config`. With `export="gcode"`, that 3MF is sliced by `slice_file` with `--dont-arrange`. Live test: cube A twice and cube B once on the CORE One config: three objects in the G-code at the packed X positions (from `objects_info`), the infill change applied, the GUI unchanged.

### 4.40 Printables

The user chose an own local version (2026-11-29) over Prusa's official MCP connector, so the MCP talks to the GraphQL API the website uses, `https://api.printables.com/graphql/`, with `urllib` only. Introspection is switched off; the fields were found by probing (an unknown field returns an error naming it), so a later API change shows up as a clean error that names the API, never as a crash.

| Operation | Used for | Found by probing (2026-11-29) |
| --- | --- | --- |
| `searchPrints2(query, printType: print, limit, ordering)` | `printables_search` | ordering values `best_match`, `popular`, `rating`, `latest`, `makes_count`; items with counts, rating, license, price, premium, nsfw, image |
| `print(id)` | `printables_model` | `stls`, `gcodes`, `slas`, `otherFiles` with size; print time, pieces, weight, nozzles, layer heights, materials, printer |
| `getDownloadLink(id, printId, fileType, source: model_detail)` | `printables_download` | a link on `files.printables.com`, valid 24 h, no login needed; since December 2026 often refused with `turnstile_verification_failed` (browser check) |

**Browser check (2.3.1).** If Printables answers `turnstile_verification_failed`, the tool stops after the first file, writes nothing and returns `blocked: true` with the model link for a download in the browser. The check is not bypassed.

`printables_download` without `confirm` returns only the plan (files, sizes, license, target folder). With `confirm=true`, sent only after the user's OK, it downloads free models only (Store / Club models are refused), only from Printables' file hosts, into `downloads/printables/<id>-<slug>/`, through a `.part` file that is then renamed; existing files are never overwritten, and the total is capped at 500 MB. Two real-API details: rating and file sizes arrive as strings (now converted; the first live run failed on `round()`), and license names contain em dashes, which the tools turn into commas. Live test: a real search, the details of 3D Benchy (3161) and its STL downloaded with exactly the listed size into a temp folder that the test removes.

### 4.41 Check before printing (preflight)

`preflight(file)` (tool `print_preflight`, CLI `preflight`) answers "can this file start on the printer as it is now?" with four read-only checks. It sends only GET requests and runs the local risk scan; nothing is uploaded.

| Check | Source | Block | Warning |
| --- | --- | --- | --- |
| Printer idle | `/api/v1/status` printer.state | not IDLE, FINISHED, STOPPED or READY | none |
| Filament | `/api/printer` telemetry.material vs the file's `filament_type` (case-insensitive) | other material loaded | printer reports none (`---`) |
| Nozzle | `/api/v1/info` nozzle\_diameter vs the file's `nozzle_diameter` | different diameter | none |
| Risk report | `gcode_risk_report` of exactly this file version (run on the spot if missing) | a high finding | a medium finding |

A check that cannot be read reports `unknown`; a binary G-code reports `file readable: warn`, because filament, nozzle and risks need the ASCII config block. `link_upload(start=True)` runs the preflight before the control gate: on a block it returns `preflight_blocked: true` with the checks, issues no one-time code and sends nothing. `override_preflight=true` (CLI `--override-preflight`), only after the user's OK, continues; the confirmation then lists the overridden blockers. An upload without start is not checked.

First real run (2026-11-29): printer IDLE, PLA = PLA, 0.4 mm = 0.4 mm; the newest reindeer export was blocked by the existing risk rule "10 layers faster than 5 s".

### 4.42 Profile recommendation by purpose

`profile_recommend(purpose, material, variant, read_live)` (CLI `recommend`) turns a purpose into a proposal. A fixed table (`PURPOSES`) keeps the advice explainable and repeatable; it follows Prusa's material guide, Prusa's advice that strength comes mostly from perimeters, and Prusa's own print preset families. It is MCP guidance, not official Prusa values.

| Purpose | Materials | Preset family | Key settings |
| --- | --- | --- | --- |
| strong | PETG, ASA, PC, PLA | STRUCTURAL | 4 perimeters, 5 top / 4 bottom, 25 % gyroid |
| outdoor | ASA, PETG | STRUCTURAL | 3 perimeters, 5 top, 20 % |
| flexible | FLEX (TPU / TPE) | BALANCED | 3 perimeters, 15 % gyroid |
| visual | PLA | BALANCED 0.15 | seam rear, 15 %, 6 top |
| draft | PLA | DRAFT | 2 perimeters, 10 %, 3 top |
| vase | PLA, PETG | BALANCED | 1 perimeter, 0 top, 0 %, no supports, spiral\_vase last |
| speed | PLA, PETG | SPEED | 2 perimeters, 10 % |

The printer variant (e.g. COREONE HF0.4) comes from the active print preset in `PrusaSlicer.ini`, else from the newest export. The print preset is the one of that variant with the family word and the closest layer height. Materials list your own filament presets of the type first, then system profiles per base name for the exact variant (else the printer's plain one), Prusament first. With `read_live` the current values are read (view restored, PrusaSlicer is never started) and settings that already fit stay out of `proposed_batch`. Nothing is applied: after the user's OK, `select_preset` and then `set_settings(proposed_batch)` with a dry run first.

### 4.43 Verified slicing

The CLI can drop or change a value without an error (an unknown key, a value out of range), so a headless slice is not trusted blindly. When a `slice_file` run finishes, `verify_slice` reads the config block at the end of the produced G-code and compares it with what was asked for: every converted change, the forced values (`post_process` empty, `binary_gcode` 0) and, for `plate_build`, the plate's own changes, which are handed over because they already sit in the plate's .ini. Numbers compare numerically (0.20 = 0.2), quotes are ignored. The result carries `verified` (matched, mismatches with expected and actual, missing); any gap sets `ok: false` with the note not to print the file before checking it.

`gcode_verify(expected, file)` (CLI `verify`) does the same for any export, for example after a GUI export: the expected values in GUI notation are converted with the file's own config as base. Text types that cannot be converted safely (such as filament\_type) are listed as skipped, not guessed. A binary G-code cannot be checked and is refused with that reason.

### 4.44 Layer picture from the G-code

`gcode_layer_image(layer, z, file, width, below)` (CLI `layer`) shows what one layer will print, without the GUI. It was planned as a picture of PrusaSlicer's preview at a given layer, but the layer slider would need keys while PrusaSlicer has no focus (unreliable) or a click (not allowed), so the layer is drawn from the G-code toolpaths instead. That also works for headless slices and while PrusaSlicer is closed.

`layer_moves` streams the existing parser and stops after the layer, so low layers of a big file are quick; `z` picks the first layer at or above that height (sequential prints repeat heights). `render_layer` fits the layer and the one below into the picture with a 3 mm margin, Y up as seen from above, line widths from `;WIDTH:`, colours from PrusaSlicer's preview legend, the layer below in grey. G2 / G3 arcs are drawn as curves: the parser's `Move` tuple got an `arc` field (i, j, clockwise). The PNG is saved in `previews/` and returned with the extruded length per feature on that layer. A typical use is a `gcode_risk_report` finding: its layer or Z goes straight into this tool.

### 4.45 Printability check: thin walls and small features

`printability_check(file, nozzle, step)` (CLI `printability`) looks for walls a 0.4 mm nozzle cannot print well, before slicing. It reads the open project's saved .3mf (or an .stl / .3mf), takes the nozzle from its config and cuts every object at sampled heights (height / 50, at least 0.5 mm).

Each cut becomes scanline intervals every 0.05 mm: exact x crossings of the cut segments, even-odd rule, so no polygon has to be assembled. A morphological opening with a disk of radius thr / 2 runs directly on these intervals (row dy is shrunk, then grown, by sqrt(r² - dy²)). The opening keeps everything at least thr wide; what it removes is thinner than thr. Right-angle corners leave only tiny residues (about 0.21 r²), which are filtered by area and size; sharp tips and fins stay, because they are real.

| Finding | Threshold | Meaning |
| --- | --- | --- |
| thin wall, high | thinner than the nozzle | may be dropped or printed too wide |
| thin wall, medium | thinner than 2 x nozzle | one line per side or less, weak |
| small island, medium | cut area below 4 x (2 x nozzle)² | small feature, fragile |

Findings at the same place in neighbouring cuts are merged into one with a Z range, so a 5 mm tall thin fin is one finding. The offline test checks 0.3 / 0.6 mm walls (also at 45 deg) as found and 0.85 / 1.2 mm walls, a block and a cylinder as clean at any scanline phase. These are MCP rules of thumb, not PrusaSlicer's own check; a finding can be looked at after slicing with `gcode_layer_image(z=...)`.

### 4.46 Height ranges and layer height profile (project copy)

In the GUI, height ranges are added through the object list's context menu and variable layer height is a panel drawn inside the 3D view; both need real clicks, which the MCP never makes. PrusaSlicer stores both in the project file, so `layer_ranges_project` (CLI `ranges`) writes them there, into a new copy of the saved project in `slices/`. The open project is never changed or opened; the user opens the copy.

| File in the .3mf | Content |
| --- | --- |
| `Metadata/Prusa_Slicer_layer_config_ranges.xml` | objects > object id (1-based model index) > range min\_z / max\_z > option opt\_key = value |
| `Metadata/Slic3r_PE_layer_heights_profile.txt` | one line per object: `object_id=N\|z;h;z;h;...` (more than 4 values) |

The layout follows PrusaSlicer's own 3MF writer. Every range gets `extruder` and `layer_height`, as the GUI adds them. Only settings PrusaSlicer offers inside a range are accepted (layers and perimeters, infill, ironing, fuzzy skin, extrusion width, extruders; not first-layer settings), ranges may not overlap (also not with ranges already in the file), and layer heights must lie within the printer's min / max layer height. All other files of the project are copied byte for byte. With `slice=true` the copy is sliced headless and the layer heights inside each range are read back from the G-code. Live check: a 20 mm cube with a 2 to 4 mm range at 0.1 mm got 0.1 mm layers there, and a profile from 0.2 to 0.1 mm at 5 mm was followed smoothly by PrusaSlicer's CLI.

### 4.47 Cost per print incl. electricity

`print_cost(file, power_w, price_kwh)` (CLI `cost`) adds the two running costs of one print from a G-code. Filament: grams from PrusaSlicer's summary times the profile's `filament_cost` per kg. Electricity: average printer power times the estimated print time (normal mode) times the price per kWh.

| Script variable (USER SETTINGS in the header) | Initial value | Use |
| --- | --- | --- |
| `PRICE_KWH` | 0.339 (33.9 ct per kWh incl. VAT, user setting 2026-11-29) | default price for print\_cost and compare\_variants |
| `POWER_W` | PLA 90 W, ABS 110 W, ASA 110 W | Prusa's CORE One figures; other materials 100 W, marked as MCP estimate |

A price or power given in the call wins. Prices are taken in the currency of the filament profiles (EUR assumed); heat-up is part of PrusaSlicer's time estimate, idle time before and after the print is not.

### 4.48 Script settings and regional number formats (1.39.1)

Every module-level constant is declared at the top of `slicemate_mcp.py`, in four blocks: **USER SETTINGS (edit here)**, version / files and folders, fixed values and tables, and runtime state. Classes only refer to them (for example `Slicer.SHOT_DIR = SHOT_DIR`); only the Win32 API bindings and the `Move` type stay next to the code that needs them. An offline test checks that no constant is declared after the first function.

| User setting | Initial value | Meaning |
| --- | --- | --- |
| PRICE\_KWH | 0.339 | electricity price per kWh incl. VAT (EUR) |
| POWER\_W | PLA 90, PETG 100, PCTG 100, FLEX 90, ABS 110, ASA 110, HIPS 110, PC 120, PA 120, PP 100 | average power while printing (W) per filament type; PLA and ABS are Prusa's figures (POWER\_W\_PRUSA), the others MCP estimates |
| POWER\_W\_OTHER | 100 | power for filament types not listed |

Numbers and regional settings: PrusaSlicer files always use a decimal point and the comma as list separator. Input from people (tool arguments, CLI on a German Windows) and OCR text may carry a decimal comma. `to_float` converts any single number with a comma or point (also thousands separators and units such as %, mm, ct); `dec_point` turns one value like `0,2` into `0.2` and never touches a list like `0.4,0.4`. Settings written into PrusaSlicer always go in with a point, because PrusaSlicer would ask about a comma in a dialog; reading back and comparing accept both.

### 4.49 Project copies: paint, settings, per-object settings (2.1.0)

PrusaSlicer 3.0.0-beta1 has a built-in MCP server that paints on models and edits the project live. PrusaSlicer 2.9 offers no interface for its painting tools, and SliceMate never clicks into the 3D view, so `project_edit` (CLI `edit`) writes the changes into a new copy of the saved project. The user opens the copy.

| Change | Where in the .3mf | Note |
| --- | --- | --- |
| Supports, seam, fuzzy skin | `3D/3dmodel.model`: `slic3rpe:custom_supports`, `slic3rpe:custom_seam`, `slic3rpe:fuzzy_skin` on `<triangle>`, plus the painting version metadata | Only the triangles of the chosen object change |
| Project settings | `Metadata/Slic3r_PE.config` | Converted from GUI notation, preset names stay |
| Per-object settings | `Metadata/Slic3r_PE_model.config`: `<metadata type="object">` | Only keys of PrintObjectConfig / PrintRegionConfig (2.9.8 source) |

**Paint format.** The attribute is a hex string read from its end, one nibble `xxyy` per node, depth first. `yy = 0` is a leaf with state `xx` (0 none, 1 enforcer, 2 blocker, 3 = extended colour state in the next nibbles); `yy = 1..3` is a split into `yy + 1` children, stored last child first, with `xx` as the special side. A triangle that is only partly in the region is split into four until its edges are shorter than `resolution` (default 0.5 mm); there its centre decides. Existing paint, also with one- and two-side splits or colours, is read and kept outside the region. At most 200,000 splits per call.

**Regions** are in plate coordinates of the object's first copy and combine all conditions: `x` / `y` / `z` ranges, `facing` with `angle`, `overhang` (downward faces flatter than the threshold, not on the bed), `all`. Paint belongs to the mesh, so all copies of an object share it. Modifiers and support volumes are not painted.

**Checks.** All parts of a request are validated before anything is written; a region without surface is refused together with the object's box. Painted supports need `support_material`; if it is off, the result carries a warning.

**Not possible in 2.9 within the design rules:** painting live in the open project, opening or switching projects, multi-material painting (not built: single-nozzle printer).

### 4.50 Model picture without the GUI (2.1.0, backlog #42)

`model_image` (CLI `model`) draws an .stl or project .3mf as an orthographic view with a depth buffer in pure Python. Painted leaves are drawn in their own colour just above the surface. Limit: 400,000 triangles.

### 4.51 Cutting and splitting (2.2.0)

PrusaSlicer's CLI cuts only at a Z height, and the GUI cut tool needs clicks in the 3D view. `model_cut` works on the mesh itself:

1. The plane is moved by a few tenths of a micrometre if mesh vertices lie on it.
2. Every crossed triangle is divided; the point on an edge is calculated once and used by both neighbours.
3. The cut edges form closed outlines. Each outline with its holes is triangulated by ear clipping. No vertex is dropped, so the cap fits the side walls exactly.
4. Pin holes are extra holes of the cap plus a wall and a floor. A place is accepted only if there is at least 1.2 mm of material around the hole at eight levels, including one below its end.
5. Self-check: every part must be watertight and the volumes of parts and holes must add up to the original (tolerance 0.01 %). Otherwise nothing is written.

Models that are not watertight are refused. Limits: 600,000 triangles, straight planes along the axes. `model_split` groups triangles by shared vertices; a cavity stays with the body around it.

### 4.52 Spools (2.2.0)

`spools.json` holds the spools, their remaining grams and a history. PrusaLink reports only the material, not a spool or a weight, so the numbers come from the user: from the scale (`gross_g` minus the empty spool) or directly. `spool_use` deducts finished prints on request only, because an aborted print would falsify the number. The previous file is kept as `.bak`; a damaged file is reported and never overwritten.

### 4.53 New filament presets (2.2.0)

PrusaSlicer loads `%APPDATA%\PrusaSlicer\filament\*.ini` at its start and fills missing keys with built-in defaults. A new preset is therefore a complete copy: a user preset file as it is, or a system preset with its inheritance resolved and `inherits` set to it. Changes are converted from GUI notation. PrusaSlicer's CLI loads a temporary copy first; only then the file is created, in exclusive mode, so an existing preset cannot be overwritten.

Until 2.7.2 this was the only write into PrusaSlicer's own folders (user decision 2026-12-24). Since 2.7.3 a calibration also updates the preset that `calibration_preset` made for it (4.63), and since 2.8.0 the own filament preset it was started for. The file from before is kept, no other preset is changed, system presets never.

### 4.54 Restoring values after a comparison (fix in 2.3.0)

On 2026-12-23 a comparison with `ironing` reported a failed write and `restored: true`, yet ironing was on afterwards. Cause: checkbox states are read from the picture of the control, after a fixed wait of 1 s. PrusaSlicer was still busy, so both the check after the click and the one before restoring saw the old picture; the click took effect later.

- Writing a checkbox now forces a redraw and polls for up to 8 s (`CHECK_WAIT_S`).
- `restore_values` writes every key back on its own, so one failure does not stop the others, and accepts the result only after two complete, correct readings with a pause between them.
- If a value cannot be restored, the result has `ok: false`, `not_restored` and a warning with the values to set.

The offline test simulates a checkbox that reacts after 0 to 4 readings; the previous code fails it. Live check in a separate PrusaSlicer with a copied data folder.

### 4.55 Calibration tests (2.3.0)

| Test | Body | How the value changes |
| --- | --- | --- |
| Max flow | Single-wall loop 110 x 40 mm in vase mode, layer 0.5 x nozzle, line 1.25 x nozzle, ridges at the steps | Wall speed lines (`G1 F`) rewritten per step: speed = flow / cross-section, taken from PrusaSlicer's own extrusion |
| Temperature | Two pillars, a bridge and a 45-degree nose per step | `M104` at the first layer of a step |
| Ironing | Up to 9 tiles, told apart by notches | Per-object settings |
| Pressure advance (2.5.0) | Hollow 90 x 50 mm box with sharp corners, two walls, seam at the back, ridges at the steps | `M572 S` at the first layer of a step |
| Pressure lines (2.5.2) | One 80 mm line per value on the bed, 20 mm slow, 40 mm fast, 20 mm slow, numbered in thousandths, in a thin frame | `M572 S` before each line |

The pressure advance tower keeps the user's speeds, line widths and layer height, because the corners must look as in a real print. The self-check looks at the value that is active at every printed move; one foreign value in a step and the file is deleted. After the last step the file's own value is set again unless the end G-code resets it.

Wide, thick lines keep the speed moderate, so the test shows the melt limit and not the acceleration; `full_speed_pct` says how much of the long wall runs at full flow. `M220` is not used because it could stay active after a cancelled print. The finished file is measured; if a step deviates, the file is deleted. The config's nozzle is compared with the printer's via PrusaLink and a mismatch is refused.

### 4.56 Series planner (2.3.0)

Start = end of the previous plate + change time, moved to the next waking time if it falls into the night; a running print goes on. If the deadline is missed, the planner reports the pieces that are in time and the longest print time per plate that would fit.

### 4.57 Opening project copies (2.3.0)

`project_open` starts a second PrusaSlicer process with the file, so the open project is never replaced. Only .3mf files in `slices/` and `backups/` are accepted and `confirm=true` is needed (user decision 2026-12-24). PrusaSlicer's question how to load the file is left to the user. All tools then work with the new window; `prusaslicer_window` switches. When several windows are open and none was chosen, the front one is used, as before.

### 4.58 Data folder and MCPB bundle (2.4.0)

`DATA_DIR` is the script folder unless the environment variable `SLICEMATE_DATA` names another one. All `*_DIR` / `*_FILE` constants for user files build on it; only `prusaslicer_manual.json` is always read next to the script (`APP_DIR`). A separate data folder is created on start and gets the included `settings_index.json` and `recipes/` once; existing files are never overwritten.

The bundle (`.mcpb`, manifest 0.4, server type `uv`) contains the script, the manual, the index and the recipe. Its manifest starts the script with `uv run` and sets `SLICEMATE_DATA` to `SliceMate` in the user folder, because Claude Desktop replaces the program folder on an update.

Flow tiles (2.6.0): up to 9 solid tiles 26 x 26 mm, sliced normally; then the filament amount (`E`) of every extruding move inside a tile is multiplied by its factor, from the second layer on. Paths, speeds and retractions stay. The amounts per tile are measured in both files and compared. The result is the extrusion multiplier used for slicing times the factor of the best tile.

The line test is the standard since 2.5.2. PrusaSlicer slices only the frame with the user's config, so heating, probing area and end G-code are its own; SliceMate inserts the lines after the last layer with the amount of filament per mm that PrusaSlicer used for the frame. The fast speed is limited to 80 % of the flow limit, 150 mm/s and the outer wall speed. Values, speeds and amounts are measured in the finished file. On the first printed tower (0.6 mm, ePLA, 225 deg C) the corners were rough from 9 mm on at every value, although the base with 0.019 was clean: a height effect, probably heat. The tower therefore no longer switches off the minimum layer time.

### 4.59 Guided calibration (2.5.0)

One JSON file per filament and nozzle in `calibration/sessions/`, next to an `.ini` copy of the settings the session started with, so later exports cannot change the basis. The previous version is kept as `.bak`; `restart` renames the old session to `.old`.

- **Order:** temperature, max flow, pressure advance, finer pressure advance, flow, finer flow, ironing (`CALIB_LEVELS`). Every test is built with the results before it (`calib_found`); pressure advance goes into the start of the G-code (`set_pressure_advance`).
- **Consistency:** a changed result makes the later ones `outdated`; they are not used until they are measured again. A best pressure advance at the end of the range is not stored, the next test continues upwards.
- **Preset:** `filament_preset_create` copies the filament's preset. The first layer temperature keeps its distance to the other layers. Temperature and flow limit that were not measured come from the settings the tests were printed with, because a project may differ from the saved preset (`taken_from_project`).
- **Pressure advance in the preset:** Prusa writes `M572` in several forms, some with nested conditions. Editing a number inside them would be fragile, so one line is added at the end, and the last `M572` wins: `{if nozzle_diameter[filament_extruder_id]==0.6 and nozzle_high_flow[filament_extruder_id]}M572 S0.023{endif} ; SliceMate calibration`. A new calibration of the same nozzle replaces its line, another nozzle gets its own.
- **Range (2.5.1):** the pressure advance test starts at 0 and ends at about twice Prusa's PLA value for the nozzle (`CALIB_PA_RANGE`). `active_pressure_advance` reads the current value from the preset text (plain number, Prusa's list per nozzle, own line); if it would be in the upper quarter, the range is widened.
- **Project and preset (2.5.1):** `calib_preset_diff` compares temperatures, flow limit and extrusion multiplier; differences are shown at the start (`preset_differs`).
- **Control print:** before the preset is written, a 40 x 40 x 10 mm block is sliced with its values, and temperatures, flow limit and the active `M572` are read from the G-code. A deviation stops the creation. The G-code stays in `calibration/`.

### 4.60 PATuner results, first layer test, report, new colour (2.6.5)

**PATuner results.** PrusaPATuner keeps every run as an `.npz` file and computes the result when its web page asks for it. `patuner_call()` asks the page on this PC (`PATUNER_URL`, default `http://127.0.0.1:8765`) and accepts only five paths (`PATUNER_PATHS`): its settings, the two lists of saved runs and the analysis of one saved run of each kind. Paths that start, cancel or change something are refused before any request, and so is an address that is not this PC; no proxy is used. `patuner_results()` takes the newest runs (at most three of each kind, not older than `hours`), keeps those at the temperature of the newest one, and returns pressure advance as their mean (rounded to 0.001) and max flow as their median (rounded down to 0.5; PATuner's own safety margin is already in it; until 2.7.1 the lowest run, which let one low outlier decide). Max-flow runs that differ by more than `PATUNER_FLOW_SPREAD` (15 % of the median) are pointed out. Runs that differ by more than 0.006 are pointed out. With `apply` the values are stored through `calib_store_external()` as results of `max_flow` and `pressure_advance` (source "PATuner"), the finer pressure advance test is marked as skipped, and later results become outdated when a value changed, exactly as after a printed test. Another nozzle than the session's is refused; a temperature more than 5 deg C away from the session's gives a warning. No new package is needed (no numpy). Checked against the adapted PATuner 0.2.2 with the runs of 2026-12-25: 0.0305 and 0.0293 give 0.030, 22.95 and 22.1 give 22.

**First layer test.** `calibration_build("first_layer")` slices tiles of exactly one layer with the user's own first layer settings. `scale_tiles(..., first_layer=True)` then changes only the extruded amount in the first layer of each tile (default -10 to +10 % in steps of 5); no height, speed or path changes, so the test cannot bring the nozzle closer to the bed. The finished file is measured again per tile. More filament in the same gap presses the line on as much as a lower nozzle with the normal amount does; `first_layer_offset()` turns the best tile into that change of the Z offset: `height x (1 / (1 + percent / 100) - 1)`, for example +5 % at 0.2 mm = -0.010 mm. `calibration_read` returns "nothing to change" for the unchanged tile, otherwise the new `z_offset` (a printer setting, not part of the filament preset; `calibration_finish` lists it under `printer_settings`). Printed once on 2026-12-26 (0.6 mm high flow nozzle, PLA, 0.2 mm first layer): the tiles show the expected order (-10 % not fully closed, +5 and +10 % rough on top) and the reading was "nothing to change". Limit: the equivalence is an approximation, and the size of a Z offset correction has not been verified on a printer yet.

**Test built outside the session.** A session only knows the tests it built itself (`tests` in the session file). A test made with `calibration_build` alone has a step list next to it but no link to a session, so `calibration_result` answered "no test built". Now this message lists the test files in `calibration/` that fit the open step (`calib_test_files()`: same kind of test, filament and nozzle, newest first, at most three), and `calibration_result(file=...)` takes such a file into the session (`calib_adopt_test()`) before reading it. A file for another filament, another nozzle or another kind of test is refused with the reason, and nothing is stored. The result is marked (`adopted` in the session, `taken_over` in the answer), because the file was sliced with its own settings and not with the session's results so far. Nothing is taken over without the explicit `file`.

**Report.** `calibration_report()` writes the session as Markdown: a head with filament, nozzle and level, the values before / after (`CALIB_NAMES`), every test with status, result, source (test file, "PATuner" or "taken over from ...") and date, and all readings from the session's history. The file gets a new name in `calibration/reports/` and is opened with mode `x`, so nothing is overwritten.

**Same filament, new colour.** `calib_session_start(..., like=...)` creates the session of the new preset and copies the results of the other session. Results of the steps of the chosen level (default `recheck`: temperature and flow) get the status `copied`: they count as open, their own test is built around the copied value, and `calib_found()` uses them until that test is read. All other results are taken over as done (`copied_from`). When a re-checked value differs, `calib_outdate()` marks the later taken-over results as outdated, as for any changed result, and `calib_view()` says so (`reused_note`). Another nozzle, the same filament or a second source for a running session are refused.

### 4.61 Feedback insights, stand check, plate fill, strength by load (2.7.1)

The four ideas came up while reading another slicer helper (see the README acknowledgements). Only the ideas were taken; methods, names and code are SliceMate's own.

**Feedback insights (#46).** `feedback_insights(filament, printer)` reads `print_feedback.jsonl` (ratings 1-5, see 4.x print feedback) and keeps the results whose filament / printer preset name contains the given text. It returns the number of prints, the mean rating, how many were good (`FEEDBACK_GOOD` = 4 or more) or poor (`FEEDBACK_POOR` = 2 or less), the mean of adhesion / strength / surface with the weakest one, and every issue that was named in at least `FEEDBACK_MIN_PRINTS` (2) prints, case ignored. For each of the ten saved key settings it groups the ratings by value; when two values have at least two prints each and their mean ratings are one point or more apart, both are reported (`better` / `worse`). From four prints on, the newer half is compared with the older half (`trend`). `warning` is set when the two newest prints were poor, or when the same issue appears in two of the newest three. `preflight()` calls it with the file's `filament_settings_id` and adds the check `past prints` with status `warn`; it can never block, and an unreadable file is ignored. Limit: this is arithmetic on few ratings and says nothing about cause and effect; the tool text tells Claude to say so.

**Stand check (#47).** `stand_check(tris)` works on the closed mesh. The centre of mass is exact (sum of signed tetrahedra to the origin). The contact area is the convex outline (`hull_2d`, monotone chain) of all vertices within 0.05 mm of the lowest point; the convex outline is the physically right support polygon, also for a part on several feet. `margin_mm` is the smallest distance from the centre of mass, seen from above, to an edge of that outline (negative: outside), and `lean_deg = atan(margin / height of the centre)` is how far the part can tilt before it falls. A cube gives 45 degrees, a block four times as tall as wide 14, a pin twenty times as tall 2.9. Below `STAND_HIGH_DEG` (8) the finding is high, below `STAND_MEDIUM_DEG` (15) medium; a centre of mass outside the contact area, or contact in only a point or a line, is high with its own advice. `printability_check` adds the result as `stand` to every object; the thin wall `summary` is unchanged. Limit: geometry only. Bed adhesion, the nozzle's forces and the half-printed part are not modelled, so a good figure does not replace a brim on a critical print. An open mesh gives no figure.

**Plate fill (#48).** `plate_fill(model)` builds the profile as `plate_build` does, reads bed, brim and skirt from it and asks `arrange_shelf` for 1, 2, 3 ... copies until they no longer fit (`PLATE_FILL_MAX` = 100). The gap between copies is at least `2 x brim + 1` mm, the distance to the bed edge `2 + brim + skirt`. Because the block is centred, a plate that fits with this edge also fits `plate_build`'s smaller one. With `slice=True` it calls `plate_build(..., export="gcode")` for one copy (temporary folder) and for the full plate (kept in `slices/`), reads PrusaSlicer's own estimates and reports seconds and grams per part and the saving in percent. A plate that fails to slice is tried with one copy less, three times. A slice that is still running after `wait_s` is reported with its job instead of figures. Limits: bounding boxes in rows without turning the part, so nesting by hand can fit more; with sequential printing a warning says that the count is too high. Not tested with a real slice in the offline suite (PrusaSlicer's CLI is simulated there).

**Strength by load (#49).** `strength_settings(level, load)` combines `STRENGTH_LEVELS` (light / firm / heavy: walls, top and bottom layers, infill) with `STRENGTH_LOADS` (any, press, bend, pull, twist, impact): each load adds to the level's numbers and sets the infill pattern, with a reason and advice on the orientation. Pressing thickens the faces and uses denser Cubic infill; bending and pulling add a wall; twisting adds two; `firm` without a load is exactly the former proposal for "strong". `recommend_profile(..., level, load)` uses it for the purpose `strong` and reports `strength`; for another purpose it says `ignored`. As before, nothing is applied: the values go into `proposed_batch` for `set_settings` after the user's OK. The numbers are the MCP's guidance, not official Prusa values.

**Default settings from the selected presets (#50).** Until 2.6.5 a headless tool without `config` started from the newest G-code in PrusaSlicer's last export folder. On 2026-12-26 that was a downloaded file for another nozzle. Now `default_config()` returns `selected_config()`: the names under `[presets]` in `PrusaSlicer.ini` (`selected_presets`), each preset read from PrusaSlicer's own folder (`full_preset`: a user preset from `<kind>/<name>.ini`, a system preset from the vendor bundles with its parents resolved), merged in the order printer, filament, print, without `inherits` and `compatible_*`, and completed once by PrusaSlicer's CLI (`--load` / `--save` in a temporary data folder) so that every default is in the file. The result is `profiles/_selected_presets.ini`; a stamp of the selection and of the preset files' dates decides whether it is written again. `slice_file`, `plate_build`, `plate_fill`, `ini_profile`, `printability` (nozzle), `calibration_build` and the calibration session use it; tools that analyse a G-code still take the newest export. If the presets cannot be read, the newest export is used as before, and every result names its file. Limit: saved presets only; a change that is not saved in the open project is not included (pass the project or a config). `CONFIG_FROM_PRESETS = False` restores the old behaviour; the offline suite switches it off so that the tester's own presets cannot influence a check.

**Sequential printing.** PrusaSlicer's command line slices a plate with `complete_objects` on without checking whether the print head collides with finished parts (seen on 2026-12-26: four parts 6 mm apart, clearance radius 75 mm). `plate_fill` therefore counts such a plate with `extruder_clearance_radius` between the copies, does not slice it and says why; `plate_build` adds a `warning` when more than one part is on the plate.

### 4.62 Flow blocks (2.7.2)

A second test for the extrusion multiplier, beside the quick flow tiles (4.x calibration). The tiles are seven layers thick and stand on the bed, so a first layer that is pressed on too much or too little reaches the surface that is judged. A recording of the print head's load cell during a tile print on 2026-12-26 also showed the force rising with the flow in every layer (about 1.8 % per 1 % flow), with flow and place on the bed mixed because all tiles are printed layer by layer. The blocks answer both points. The idea of a flow test part off the first layer is CNC Kitchen's "Simple extrusion test part" (a plate on supports); geometry, layout and code are SliceMate's own.

**Part.** `ironing_tile(i, h)`: 26 x 26 mm, `CALIB_BLOCK["height"]` = 5 mm thick (25 layers of 0.2 mm; `step_height` 4-10), i notches in the front edge that run down the whole side. Solid (100 % rectilinear), one perimeter, top surface, speeds, cooling and line widths from the user's own presets. `raft_layers` = `CALIB_BLOCK["raft_layers"]` (4): every block stands on its own raft.

**One after another.** `complete_objects` is switched on. PrusaSlicer's command line slices such a plate without checking whether the head hits finished parts, so `sequential_slots(cfg, size, grow)` sets the places: a centred grid in which two blocks are `extruder_clearance_radius + CALIB_BLOCK["margin"]` (2 mm) apart and a raft (it reaches `raft_expansion + raft_first_layer_expansion` beyond the block) stays `CALIB_BLOCK["edge"]` (3 mm) from the edge of the bed. A 250 x 220 mm bed with a 75 mm radius has 3 x 2 places. When `raft_contact_distance` is larger than `support_material_contact_distance`, PrusaSlicer reports an "empty layer" under every block, so the raft gap is lowered to the support gap for this test.

**Values.** Unlike the tiles, the row is not built around the current value: it is built around a multiplier of 1.0, and its values are absolute multipliers. Without `start` / `end`: `CALIB_BLOCK["step"]` (5 %, or `step`) around 1.0, with the largest odd number of blocks that fits beside the last one (5 blocks: 0.90 to 1.10). The last block always has the value of the filament preset (`reference` in its step, `reference_block` and `multipliers` in the result), so the present state is printed beside the row. `start` / `end` / `step` are deviations from 1.0 in %; more blocks than places beside the preset's block are refused, as is a value beyond 20 %. The file is sliced with the preset's multiplier, so a block's factor is its multiplier divided by the preset's; `value` and `measured` of a step are deviations from 1.0.

**Only the presets.** The test prints with the filament preset as it is: `found` (values of a running calibration) and a `temperature` argument are not used, none of the overridden settings belongs to the filament preset, and after slicing `filament_changes` compares every setting of the filament preset (`filament_keys`: the keys of the selected filament preset, or by name when the presets cannot be read) with the config block of the finished file. A difference fails the self-check, as does a file without a config block (`filament_settings` in the result: preset, number compared, changed). A setting the slicer does not write into the file is listed as `not_in_file` and not counted (seen with PrusaSlicer 2.7.2 reading presets of 2.9.8). The filament's flow limit stays as well, so a block above 1.0 runs above it, as a real print with that multiplier would (`flow_note`). Saved presets only: a change that is not saved in PrusaSlicer is not seen.

**File.** `scale_blocks` multiplies the extruded amount of every part move inside a block's box, in all layers of the block; moves of the raft (`CALIB_SUPPORT`), retractions and the purge line stay. `measure_blocks` reads raft and part filament, first and last line and top Z per box from the raw and from the finished file. A block is `ok` when its amount changed by the wanted percentage (0.1), its raft exists and is unchanged, and `blocks_one_by_one` finds that every block ends before the next begins. Otherwise the file is deleted, as for every test.

**Reading.** `calibration_read(tile=n)` gives the multiplier of block n. Best block at the end of the range: `next_test` with the same number of steps beyond it, never past 20 %. Otherwise, after a coarse run, `fine_test` holds the finer row around the chosen value (2 % steps, 4 % to each side); nothing has to be stored in the preset before, because the values are absolute. The preset's block is no end of the range. In the guided calibration the tiles remain the test of the flow step (`CALIB_KIND`); `calib_test_kinds` accepts a printed block test for it (`file=`).

**First print (2026-12-26, white ePLA, 0.6 mm nozzle).** Six blocks: 54 min of printing (the slicer said 50), 61 min with heating and levelling. 0.90 and 0.95 showed lines apart, 1.00 and 1.01 were closed and even, 1.05 was visibly overfilled (beads along the edge, a blob in the start corner, rounded notches) although it FELT the smoothest, 1.10 was rough with bulging walls. Hence the reading text says to look first and never to choose by touch alone. A load cell recording of the same print agreed: the nozzle force followed the multiplier (correlation 0.99), stayed flat through the layers up to 1.01, rose a little at 1.05 and by a third at 1.10, and the preset's block read like the 1.00 block at another place and 27 minutes later.

**Cross-check with the load cell (experimental).** The same print was started through PrusaPATuner's Live Map, which records the nozzle force (`loadcell_value`) and the head position. Evaluated by hand from that recording, median force in the middle layers of each block: 0.90 3225, 0.95 3655, 1.00 3979, 1.05 4464, 1.10 5065, preset 1.01 3956 (firmware units). Through the layers the force stayed flat up to 1.01, rose by about 8 % at 1.05 and by 35 % at 1.10: surplus only adds up when the block is overfilled. The force during fast travel moves showed the sensor baseline rising by about 700 units in the first 15 to 20 minutes and staying flat afterwards, so the first two blocks read too low without a correction. What this supports: the load cell can confirm a flow decision made by eye and flags overfilling of about 5 % or more. What it does not: it is one run on one printer, it cannot separate 1.00 from 1.01, too little material shows only weakly, and neither SliceMate nor PATuner evaluates blocks by itself. In that run the position stream started 35 minutes late (cause not found), so the first three blocks were separated by the repeating force pattern, not by position.

**Limits.** Not sliced in the offline suite: PrusaSlicer is simulated there by a file with rafts and parts at the computed places. Checked once with a real slice (PrusaSlicer 2.7.2 for Linux, the author's presets for a 0.6 mm nozzle, start G-code replaced because that version does not parse it): 5 blocks, 77.6 mm between two parts, rafts 4.8 mm inside the bed, printed in the order 1 to 5, 29 layers each, about 41 min and 26 g (before the reference block was added). With every slice, the self-check of the finished file confirms raft, amounts and sequence. A single small block prints short layers, so the slicer's cooling slowdown can act; that is the same for all blocks. Time and filament are several times those of the tiles.

### 4.63 Preset first (2.7.3)

**Idea.** Until 2.7.2 a calibration kept its results in the session and wrote one new preset at the end. For a new filament the order is now the other way round: the filament preset is made first and is the only source of the filament settings; the session is the journal.

**Creating (`calibration_preset`).** `filament_preset_create` writes a complete copy of the base with the values of the data sheet (`preset_data_values`): single values (`PRESET_DATA`), temperature ranges (`PRESET_RANGES`) and free settings. A range keeps the base's value when it lies inside, else the nearest limit; without a number in the base, the middle rounded to `PRESET_TEMP_STEP`. The first layer keeps its distance and stays inside the range. A data sheet type that differs from the base's is pointed out. What was given is kept in `PRESET_DIR/<name>.json` (data, ranges, versions).

**Versions.** One line per state in the filament notes: `SliceMate preset v<version>, <date>: <text>` (`PRESET_VERSION_LINE`, read by `preset_versions`, the last line counts). `PRESET_VERSIONS`: blank 0.0.1, data 0.1.0, final 1.0.0. `preset_next_version`: a result raises the last number (a blank copy starts at 0.1.1), the finish gives 1.0.0 and later the next middle number. `preset_final` is true for x.y.0 with x of at least 1. A copy of a versioned preset starts at 0.1.0 again and takes over the ranges of its base.

**Session.** `calib_session_start` recognises such a preset (`preset_first`: one of the user's own presets with a version line; named with `filament`, or the selected one) and marks the session `preset_first`. `preset_first_config` builds the settings file with `selected_config(filament=..., out=...)`: printer and print preset as selected in PrusaSlicer, the filament preset as saved. `calib_preset_refresh` does this again before every test and stops when another nozzle is selected or the version line is gone; `preset_nozzle_note` warns when the preset's own condition names another nozzle. The temperature test covers the data sheet range unless a range is asked for.

**Existing presets (v2.8.0).** `preset_first` accepts every preset of the user's own; without a version line it counts as 1.0.0 when its notes say Fully Calibrated, else as 0.1.0, and the first change writes the first version line. `calibration_finish` without `name` writes into the existing preset also for a session started from a file; a system preset is refused. `preset_warning` points out a preset calibrated for another nozzle.

**Updating (`filament_preset_update`).** Only presets of the user's own are accepted; a title comment in the first line is kept. The new file is checked by PrusaSlicer's CLI as a temporary copy; the old file is copied to `PRESET_VERSIONS_DIR` (`<name>_v<version>_<time>.ini`); the new one replaces it in one step (`.tmp` + rename). Pressure advance is one line at the end of the start G-code for the calibrated nozzle (`add_pressure_advance`). Not while a PrusaSlicer main window is open (`slicer_open`): PrusaSlicer reads presets only at its start and writes its own state back when the user saves.

**Sync (`calib_preset_sync`).** Called after every reading (`calib_session_read`), after PATuner values are stored, before every test and at the finish. It writes the valid results where the preset still has other values; the first layer temperature keeps its distance. Nothing differs: nothing written, no new version. A failure is kept as `preset_pending` in the session; the next test is not sliced before the preset has the results.

**Finish (`calib_preset_finish`).** Every step of the level must be done or left out ("copied" and "outdated" count as open). Plan first; with `confirm` the preset is synced, the control block is sliced and checked (`calib_control`), and the final version line is written. No other preset is created; `name` and `base` are refused.

**Status line (v2.7.24).** `Calibration: Fully | Partly | DataSheet Calibrated (<nozzle>, <date>)` below the first line of the notes (`CALIB_STATUS_RE`). `calibration_preset` writes DataSheet, the sync Partly, the finish Fully (levels in `CALIB_STATUS_FULL`; quick and single tests stay Partly). For a session on another preset `calib_status_mark` changes only that line, and only when it exists: after a result, a skip, PATuner values and at `calibration_cycle` status. Fully then needs the results in the saved preset. Not while PrusaSlicer is open; the old file goes to `PRESET_VERSIONS_DIR`.

**Pre-print check.** `preset_calibration_note` gives a warning (never a blocker) when the file's filament preset has a version line that is not final. A calibration test (step list next to the file) gets none.

**Limits.** The calibration tests still set the first layer to the test temperature, as before. The session's results are still passed to `calibration_build`; after the sync they equal the preset. A complete printed calibration in this mode has not been done yet: the offline suite simulates the slicer, and one run with the real PrusaSlicer on a copy of a preset folder covered preset, temperature test, update and control print.

### 4.64 Print watcher and PC settings (2.7.4)

**Process.** `print_watch("start")` starts this script again with `--watch <folder> <interval>` (hidden console, own process group, outside the Claude app's job object where Windows allows it). `watch_loop` keeps one ffmpeg open on the RTSP stream (`camera_stream`, one JPEG per interval through a pipe, cut by `jpeg_split`), asks `link_status` every `WATCH_STATUS_S` seconds and writes `frame_*.jpg`, `live.jpg`, `frames.jsonl` and `state.json` (heartbeat). A stream that ends or hangs is opened again; status errors are counted, not fatal.

**End.** Print over (`WATCH_OVER` after `WATCH_ACTIVE`, plus `WATCH_TAIL_S`), a file named `stop` in the folder, no print or no printer for `WATCH_WAIT_MIN` minutes. A run without a heartbeat for `WATCH_DEAD_S` seconds is reported as not running. Only one watcher at a time.

**PC settings.** `user_setting` reads `slicemate.ini`, defaults in `USER_INI`. `gpu_cards` lists the cards through DXGI (index = DirectML device number, 0 = main screen); `gpu_choice` applies `[gpu] card` and falls back to the processor with a note.

**Limits.** Z and progress are as old as the last status (up to 5 s).

### 4.65 Print inspection (2.7.5, experimental)

**Start (2.8.6).** The watcher itself starts the inspection and keeps it running (`InspectKeeper`, called every 5 s from `watch_loop`): up to 4 starts, 10 s apart, again when the process ends or gives no sign of life for 60 s, one notification when it does not run at all. Output of uv goes to `inspect.log`. `inspect_pythons` gives the Python of SliceMate first and uv's 3.12 as the reserve. Reason: the Claude app is a packaged app, Windows redirects its AppData folder, and uv then stopped with exit code 2 ("Missing expected target directory for Python minor version link"), unseen, because its output was thrown away. A second inspection of the same run ends by itself; alarms are kept after a restart.

**Position of the nozzle (2.8.6).** `PrinterMetrics` keeps the newest position (`nozzle`, at most 1 s old) and the way in steps of 0.2 s (`new_way`). The watcher writes `nozzle: [x, y, z]` into each line of `frames.jsonl` and the way into `nozzle.jsonl` (`[t, x, y, z]`, same clock as `t`). The position belongs to the moment the picture arrived; the delay of the camera stream is not measured yet, that is what `nozzle.jsonl` is for.

**Process.** After the watcher, `inspect_start` starts this script with `--inspect <folder>` through uv, with `INSPECT_PACKAGES` (onnxruntime-directml, pillow, numpy) added for this process only. `inspect_loop` follows `frames.jsonl`, judges pictures taken in state PRINTING, writes `inspect.jsonl` (score per picture) and `inspect.json` (state, shown by `print_watch status`) and ends with the watcher.

**Why parts.** The model scales its input to 416 x 416. In the whole FHD picture a 2 cm tangle scored 0.12 to 0.15 and one behind the crossbar 0.05. `inspect_parts` cuts squares of 640 pixels (of 1080), overlapping, three times with shifted cuts (22 parts): the same cases score 0.30 or more. A larger model input did not help.

**Alarm rule.** `INSPECT_HITS`: 3 of the last 5 pictures at or above the limit (0.25). `INSPECT_AGAIN_MIN` between two alarms. A backlog is skipped, only the newest pictures count.

**Graphics card.** `gpu_choice`; DirectML, else the processor. The result is the same on both.

**Limits.** Tested on 2026-12-27 with 36 pictures of real ASA tangles in four situations and the 580 pictures of one good print: the tangles always scored 0.30 or more; one good picture scored 0.40 (rough surface under the nozzle), one 0.21, all others 0.17 or less, no alarm. Tall parts, supports, other colours and other camera positions are untested.

### 4.66 Around the watched print (2.7.6, experimental)

**Camera.** ffmpeg drops damaged pictures (`-flags -output_corrupt`). A second viewer (measured 2026-12-27) causes decoder errors in the new connection. After the print `watch_loop` continues for `WATCH_TAIL_S`, and up to `WATCH_TAIL_MAX_S` while no picture has arrived since the end.

**Time-lapse.** `watch_main` calls `timelapse` after the watcher (`[watch] timelapse = off` prevents it). `timelapse_pick` starts at the first three pictures in a row with Z between 0.05 and 1 mm and thins evenly to `TIMELAPSE_MAX_S`. The JPEG files go into ffmpeg's standard input. `TIMELAPSE_ENCODERS` are tried by the card's name, then libx264.

**Phone.** `phone_send`: one HTTP PUT to `<server>/<topic>` with title, message and the picture (at most 1280 px). Any error is returned as text without the topic and never stops the inspection.

**Live page.** `--page` runs `page_server`, bound to 127.0.0.1. Requests with another Host header are refused; changes need the header `X-SliceMate`, which a foreign web page cannot send. Addresses are fixed, nothing from a request is used as a path. The data come from `page_data` (newest run). Since 2.7.7 `watch_values` keeps the printer's values in the state and every `WATCH_HISTORY_S` the temperatures in `values.jsonl`; the page gets at most `PAGE_POINTS` of them. The glow of the drawn nozzle follows its real temperature, the drawn fans turn 60 times slower than the real ones. Movement stops when the system asks for reduced motion. `live_picture` (2.7.8) says whether `live.jpg` is fresh: the watcher runs and the file is younger than `PAGE_FRESH_S` or three intervals; otherwise the page shows a text instead.

**Printer metrics (2.7.10).** `PrinterMetrics` listens on UDP `[metrics] port` for `chamber_temp`, `chamber_ttemp` and `xbe_fan` (fan 3 = filtration; firmware `xbuddy_extension.cpp`). The port is opened exclusively, only while a print runs and not for file names of PrusaPATuner (`METRICS_OTHER`), and closed when the print is over. Values older than `METRICS_FRESH_S` are dropped.

**Verdicts.** `feedback` writes `watch/feedback/feedback.jsonl` and a copy of the picture. `alarm_level` is the third highest of the last five scores: the limit at which the alarm would just have come. `limit_advice` proposes the middle between the highest false and the lowest real level; when they overlap it says that the limit cannot separate them.

## 5. Safety model

The tool never decides for the user where PrusaSlicer asks, and never writes where a write would be silently ignored or harmful. Each safeguard has a defined result field.

| Safeguard | Rule | Result when it applies |
| --- | --- | --- |
| Dialog guard | Before and after every input (and after every wheel step), any visible top-level PrusaSlicer window other than the main window, popups and tooltips that has a title or at least one button counts as a dialog (untitled windows without buttons are notifications, e.g. after slicing); input stops immediately | `ok: false`, `dialog_open: true`, `dialogs` \[{title, buttons}\] |
| No dialog answers | The tool never clicks a dialog button; the user answers in PrusaSlicer | note: "Answer the dialog in PrusaSlicer" |
| Greyed-out fields | A disabled control or disabled parent is not written (it would have no effect) | `ok: false`, `enabled: false`, `enabled_when` from the manual |
| Multi-line fields | G-code and notes are never written | `ok: false`, error text |
| Read-back | Every write is read back and compared unit-aware | `before`, `after`, `ok` |
| Choice without side effects | Choice lists are set with one click on the target entry, not by stepping through values | `method: list` (or `wheel` as fallback) |
| Ambiguity | Preset or choice names that match several entries are refused | `ok: false`, `candidates` |
| Risky menu commands | Only view, tab, select and info commands run directly (`MENU_SAFE`); everything else needs `confirm=true`, which Claude only sends after the user agreed | `needs_confirmation: true` |
| Disabled menu items | Not sent | `ok: false`, "menu item is disabled" |
| Dry run | `dry_run=true` resolves and reports, writes nothing | `dry_run: true` |
| Serialization | `GUI_LOCK` lets only one GUI operation run at a time | none (transparent) |
| Clean errors | `graceful()` maps `NotRunning`, `KeyError`, `ValueError`, `RuntimeError`, `FileNotFoundError` to results | `ok: false`, `error` or `prusaslicer_running: false` |
| Isolated CLI runs | prusa-slicer-console (ini validation, slice\_file) always gets a temporary --datadir, an empty post\_process and binary\_gcode = 0; it never reaches the running GUI, user presets or PrusaSlicer.ini, and never overwrites a file | forced values listed in the result |
| Invisible one-time codes | No code is issued while a Windows switch hides notifications; a failed toast withdraws the code | notifications\_off: true, the switch named |
| Proposals only | diagnose\_print and ini\_profile never change the open project or a preset | proposed\_batch / a file in profiles/ |
| Downloads | printables\_download shows the plan first; confirm=true only after the user's OK; free models only, Printables file hosts only, never overwrites, 500 MB limit | needs\_confirmation: true, files, license, folder |
| Pre-print gate | printer\_upload with start runs print\_preflight before any code is issued; a block (printer busy, other filament or nozzle, high risk findings) stops it unless override\_preflight=true after the user's OK | preflight\_blocked: true, checks; overridden blockers shown in the confirmation |

**Batch pre-check (since 1.10.0):** `set_settings` and `snapshot_restore` simulate a batch before writing. If it would trigger a known warning dialog even in the best order, the result is `ok: false` with `warnings` and an empty `results` list: nothing was written. Claude explains the warning to the user and repeats with `ignore_warnings=true` only after the user agrees. Snapshot restores never switch presets on their own.

**What the tool cannot prevent:** PrusaSlicer's own reactions to a valid value. Example: setting `fill_density` to 100 % with Gyroid makes PrusaSlicer ask whether to switch to Rectilinear. The guard detects the dialog and stops; `explain_setting` lists such warnings in advance so Claude can mention them before writing.

**Process access:** the server opens the PrusaSlicer process with `PROCESS_VM_OPERATION | VM_READ | VM_WRITE | QUERY_INFORMATION` only for the scratch buffer used by tooltip and tree-view messages. It writes no other memory and no files except `settings_index.json`.

## 6. Data files

Two JSON files sit next to the server. Both start with an `_about` section that documents their fields; the code ignores it.

### 6.1 settings\_index.json (cache)

| Field | Content |
| --- | --- |
| `keys` | setting key → \[tab, page\], e.g. `"retract_length[0]": ["printer", "Extruder 1"]`; 364 entries (3 GUI-only pseudo keys are ignored on load) |
| `pages` | tab → page names in tree order: print 10, filament 7, printer 6 |
| `prusaslicer` | Version the index belongs to; a different running version triggers a rebuild |
| `updated` | Local time of the last write |
| `_about` | Self-description, rewritten on every save |

It is built by walking all 23 pages once (about 25-30 s, the user's tab and page are restored afterwards) and corrected one entry at a time when a setting turns up elsewhere. Writes are atomic (temp file + `os.replace`). Deleting the file is safe.

### 6.2 prusaslicer\_manual.json (reference)

589 entries, one per setting of PrusaSlicer 2.9.7 (plus filament overrides and per-axis machine limits).

| Field | Meaning | Source |
| --- | --- | --- |
| `label`, `type`, `mode`, `description`, `unit`, `category`, `min`, `max`, `ratio_over`, `values` | Official definition | PrintConfig.cpp |
| `builtin_default` | PrusaSlicer's internal default, not the selected profile's value | PrintConfig.cpp |
| `gui` {tab, page} | Where the editable field is (343 entries) | settings\_index.json |
| `enabled_when`, `controlled_by` | Condition under which the field is editable (194 entries) | ConfigManipulation.cpp, Tab.cpp |
| `affects` | Reverse of `controlled_by` | derived |
| `warnings` | Dialogs PrusaSlicer shows (8 dialog types) | ConfigManipulation.cpp, Tab.cpp |
| `claude_note` | Practical guidance, not official (47 entries) | notes.py |
| `overrides` | For `filament_*` overrides: the printer setting replaced | derived |
| `gui_access` {kind, how} | Why there is no normal field and how to reach it (246 entries) | build\_manual.py |

`gui_access` kinds: `not_fff_gui` 184 (SLA or hidden), `cli_only` 37, `internal` 10, `dialog` 8, `mmu_only` 5, `object_only` 2. Every entry has either `gui` or `gui_access`, which the test suite checks.

### 6.3 Manual build pipeline (`manual_builder/`)

1. Get the sources of the target version: `git show version_2.9.7:src/libslic3r/PrintConfig.cpp` (and `ConfigManipulation.cpp`, `Tab.cpp`). The 2.9.7 files are included for comparison.
2. `parse_printconfig.py PrintConfig.cpp defs.json` extracts 559 option definitions with regular expressions over the `this->add(...)` / `def->...` blocks.
3. Update `rules.py` by hand from the C++ toggle and dialog logic; extend `notes.py` as needed.
4. Refresh GUI locations with `--cli index` against the installed PrusaSlicer.
5. `build_manual.py --defs defs.json --index ..\settings_index.json --out ..\prusaslicer_manual.json --version X.Y.Z` merges everything, adds filament overrides, machine limits and `gui_access`, and prints consistency checks.

The build is reproducible: rebuilding on the PC produces a manual identical to the deployed one.

### 6.4 snapshots/\<name>.json

| Field | Content |
| --- | --- |
| `values` | key → {tab, page, type, value, enabled, multiline?}; 361 settings on the CORE One profile |
| `presets` | print / filament / printer preset names at capture time |
| `name`, `note`, `project`, `modified`, `prusaslicer`, `created` | Metadata |
| `_about` | Self-description |

The folder is created on the first `snapshot_save`. Files are only written by the server and can be deleted freely; `snapshot_list` shows what exists.

## 7. Technical dependencies

The server needs Windows 11 26H2, a running PrusaSlicer 2.9.8 and uv; uv installs the Python packages on first start from the PEP 723 header in the script. Versions below are the ones verified on the target PC.

| Component | Requirement | Verified version | Purpose |
| --- | --- | --- | --- |
| Operating system | Windows 11 26H2, 64-bit | Windows 11 Pro 26H2 (build 26300) | Win32 API, Windows OCR |
| PrusaSlicer | 2.9.8, FFF printer, wxWidgets GUI | 2.9.7, 2.9.8 | The application being controlled |
| uv | any current release | 0.13.10 | Runs the script, resolves dependencies, caches environments |
| Python | ≥ 3.11 (`requires-python`) | 3.13.17 (chosen by uv) | Runtime |
| `mcp` | ≥ 1.2, < 2 | 1.25.0 | FastMCP server, stdio transport (2.x removed `mcp.server.fastmcp`) |
| `winrt-runtime` | latest | 4.2.1 | Python projection of Windows Runtime |
| `winrt-Windows.Media.Ocr` | latest | 10.0.28000.2957 | OCR engine |
| `winrt-Windows.Graphics.Imaging`, `winrt-Windows.Storage.Streams`, `winrt-Windows.Foundation`, `winrt-Windows.Foundation.Collections`, `winrt-Windows.Globalization` | latest | same release line | Bitmap and buffer types for OCR |
| OCR language | at least one Windows OCR language installed | de-DE | `OcrEngine.try_create_from_user_profile_languages()` |
| PrusaSlicer language | English (Configuration > Language) | English | menu bar read in `Slicer.__init__()`: `menu_titles()`, `gui_language_problem()`; another language stops every tool with a clear message (since 2.6.4) |
| Claude desktop app | MCP support | Microsoft Store version | Starts the server over stdio |

**Standard library only otherwise:** `ctypes` (Win32), `json`, `re`, `difflib`, `struct`, `threading`, `asyncio`, `concurrent.futures`, `pathlib`. urllib.request for PrusaLink (HTTP digest auth or X-Api-Key). No pywin32, no Pillow, no UI-automation framework.

**Win32 APIs used**

| DLL | Functions |
| --- | --- |
| user32 | `EnumWindows`, `EnumChildWindows`, `GetWindowThreadProcessId`, `GetClassNameW`, `SendMessageW`, `PostMessageW`, `IsWindow`, `IsWindowVisible`, `IsWindowEnabled`, `IsIconic`, `ShowWindow`, `GetParent`, `GetWindowRect`, `GetClientRect`, `GetWindowLongW`, `GetDpiForWindow`, `SetProcessDpiAwarenessContext`, `PrintWindow`, `GetDC`, `ReleaseDC`, `GetMenu`, `GetMenuItemCount`, `GetMenuStringW`, `GetSubMenu`, `GetMenuItemID`, `GetMenuState` |
| gdi32 | `CreateCompatibleDC`, `CreateCompatibleBitmap`, `SelectObject`, `StretchBlt`, `SetStretchBltMode`, `GetDIBits`, `DeleteObject`, `DeleteDC` |
| kernel32 | `OpenProcess`, `VirtualAllocEx`, `VirtualFreeEx`, `WriteProcessMemory`, `ReadProcessMemory`, `CloseHandle` |

**Window messages:** `WM_SETTEXT`, `WM_GETTEXT(LENGTH)`, `WM_KEYDOWN/CHAR/KEYUP`, `WM_MOUSEMOVE`, `WM_LBUTTONDOWN/UP`, `WM_MOUSEWHEEL`, `WM_COMMAND`, `BM_CLICK`, `TTM_GETTOOLCOUNT`, `TTM_ENUMTOOLSW`, `TTM_GETTEXTW`, `TVM_GETNEXTITEM`, `TVM_GETITEMW`, `TVM_SELECTITEM`.

**PrusaSlicer GUI assumptions** (the points most likely to change in a new version): the tooltip suffix `parameter name : <key>`; window classes `wxWindowNR`, `SysTreeView32`, `tooltips_class32`; the top bar `control` with `panel` children in the order Plater, Print, Filament, Printer; the orange checkbox fill; the preset combo above the page tree.

**Claude app configuration** (Store version: `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`):

```json
"slicemate": {
  "command": "uv",
  "args": ["run", "C:\\path\\to\\SliceMate-mcp\\slicemate_mcp.py"]
}
```

The server log is `%LOCALAPPDATA%\Claude\Logs\mcp-server-slicemate.log`; server logging is set to WARNING so the log stays quiet.

## 8. Testing and quality

On v2.3.0 all offline checks and the groups `calibration live`, `cut live`, `filament preset live`, `project edit live` and `ranges live` pass (PrusaSlicer 2.9.8). The last full run was on v1.39.1 with 373 of 373 checks, and on v1.39.2 248 offline checks plus the live groups of each change; each feature runs only its own test groups (--only) and the full suite runs after every third feature, including the real printer status, a real camera frame, a risk report on the newest export, an .ini read back by PrusaSlicer's CLI and a headless CLI slice (2026-11-28), and every live change is restored, so the project ends with its unsaved-changes flag unchanged.

| Area | Checks | What is verified |
| --- | --- | --- |
| Offline: matching and values | 15 | `norm` OCR folding, `similar` exact / partial / empty, unit-aware `same`, checkbox words, duration parsing, first-number parsing |
| Offline: manual and helpers | 9 | `manual_entry` with `[0]`, unknown keys, typo suggestions, search, key variants, ambiguity rule, menu text cleanup, 589 entries, every entry has `gui` or `gui_access` |
| Live: reading | 4 | Status; one setting on each of print, filament (`temperature[0]`) and printer |
| Live: write round trips | 9 | Text (`fill_angle`), editable dropdown (`fill_density`, no popup left open), checkbox (first editable one), choice list (`top_fill_pattern`), each set and restored |
| Live: refusals and errors | 4 | Greyed-out field refused (`ironing_speed`), already-set value accepted on a greyed field, typo error with suggestion, dry run writes nothing |
| Live: presets, menu, index | 6 | Preset list read, dry-run match, menu read, risky command held back, safe command runs, index lookup |
| Live: slicing | 4 | Slice ok, time and filament > 0, weight > 0, `read_slice_info` matches |
| Live: batches | 4 | Controller first when switching on, dependent first when switching off, dialog pre-check refuses, nothing written |
| Live: snapshots | 3 | Save (> 300 settings), diff finds exactly one changed value, restore brings it back; test snapshot removed |
| Live: end state | 2 | Unsaved-changes flag as before, no dialog open |

**Added in 1.11.0 (12 checks):** preset changes (a changed filament value is detected, then gone after restore), GUI mode round trip (an Expert-only setting read in Normal mode, mode restored), recipes (save, typo refused, dry run, test recipe removed), plater objects (rows and selected object info), printer status (clean "not configured" answer until `prusalink.json` exists).

**Added in 1.12.0 (14 checks):** G-code post-processing on a synthetic file (pause above 4.0 mm lands before layer 21, filament and temperature change, original unchanged, three invalid inputs refused), PrusaLink upload and control against a simulated printer on localhost (nothing sent without confirmation, upload with start flag, pause, status), screenshot (valid PNG of the 3D view), variant comparison (one variant sliced, original value restored). The real printer test is skipped with an explanation while the printer is unreachable.

Additional scenarios verified manually during development: PrusaSlicer closed (clean `prusaslicer_running: false`), minimized (restored without focus), on the second monitor at 144 DPI left of the primary, preset switching between two filament profiles, and the 361 real index keys all resolving to manual entries.

**Code review (v1.8.0) findings fixed**

| Kind | Finding | Fix |
| --- | --- | --- |
| Bug | Dropdown list could stay open after Enter (popup reused) | Popup found by position |
| Bug | Ambiguous value and other errors escaped as exceptions | `graceful()` covers all error types |
| Bug | Per-extruder keys like `temperature[0]` not found | Key variants with and without index |
| Bug | `5%` compared equal to `5mm` | Units must match |
| Bug | Greyed field refused even when already at the requested value | "already set" checked first |
| Weakness | Multi-line fields writable | Refused, 5-line preview |
| Weakness | Concurrent tool calls could interleave input | `GUI_LOCK` |
| Weakness | Index write not atomic | Temp file + replace |
| Weakness | Index rebuild left a different tab shown | View restored |
| Weakness | No warning for other PrusaSlicer versions | Version warning in status |
| Weakness | Unchecked memory allocation, zero-size capture | Checks added |
| Weakness | Fixed preset width, OCR engine recreated each call (v1.8.1) | DPI scaling, cached engine |

**How to run:** open a saved project in PrusaSlicer, then `uv run -q --with "mcp<2" --with winrt-... python test_live.py` (about 4 minutes), or add `--offline` for the GUI-free part only.

## 9. Operations and maintenance

Deployment is copying files into the MCP folder and restarting the Claude app; there is no installer and no service.

**Folder layout**

| Path | Role | Changed by |
| --- | --- | --- |
| `slicemate_mcp.py` | Server; header documents code map, design rules, extension guide | developer |
| `settings_index.json` | GUI location cache | server (automatic) |
| `prusaslicer_manual.json` | Reference data | `manual_builder/build_manual.py` |
| `test_live.py` | Test suite | developer |
| `README.md` | Setup, usage, troubleshooting, version history | developer |
| `manual_builder/` | `parse_printconfig.py`, `build_manual.py`, `rules.py`, `notes.py`, `defs.json` (the C++ sources are fetched, see README) | developer |
| `profiles/` | Generated PrusaSlicer .ini files (ini\_profile); the user loads them in PrusaSlicer | server (on request) |
| `slices/` | G-code from slice\_file (headless CLI), a new name per run | server (on request) |
| `downloads/printables/` | Files from printables\_download (on request), one folder per model | server (on request) |

Since 1.10.0 the folder also holds `snapshots/` (created by the server on the first snapshot) and `docs/` (this documentation).

**Deploying a change**

1. Edit the script and check it: `python -m py_compile slicemate_mcp.py`.
2. Run `test_live.py` against a saved project; all checks must pass.
3. Restart the Claude app; confirm with `prusaslicer_status` that `mcp_version` shows the new version.

**After a PrusaSlicer update**

1. `uv run slicemate_mcp.py --cli status`: a `warning` appears if the manual was made for another version.
2. The index rebuilds itself on first use, because the version is stored in it.
3. Run the tests. If something fails, check the GUI assumptions listed in section 7 first.
4. If settings were added or changed, rebuild the manual (section 6.3) and set `MANUAL_VERSION`.

**Extending**

- **New tool:** add a `Slicer` method, then a `@mcp.tool()` `@graceful` function in `build_server()`. The function's docstring is the description Claude sees.
- **New safe menu command:** add its lower-case path prefix to `Slicer.MENU_SAFE`, only for view or info commands.
- **New field kind:** extend `field_of()`, `read()` and `write()`, and add a round-trip test.
- **New dependency rule or note:** edit `rules.py` / `notes.py`, rerun `build_manual.py`.
- Keep the design rules: posted messages only, never answer dialogs, read back every write, look up handles fresh, every tool returns a dict.

**Troubleshooting**

| Symptom | Cause | Action |
| --- | --- | --- |
| `prusaslicer_running: false` | PrusaSlicer not open | Start it and open a project |
| `dialog_open: true` | PrusaSlicer shows a dialog | Answer it in PrusaSlicer, retry |
| `field is greyed out` | Disabled by another setting | See `enabled_when`, change the controlling setting first |
| `not found in the GUI` | Expert mode off or field hidden | Switch PrusaSlicer to Expert mode |
| Preset not found or ambiguous | OCR spelling or similar names | Use the full name from `list_presets` |
| Server missing in Claude | Start failure | Read the server log; run `uv run slicemate_mcp.py --version` |
| Wrong locations after an update | Stale index | `rebuild_index` or delete `settings_index.json` |

## 10. Limits, known issues and version history

**Limits by design**

- Windows only; FFF printers only (SLA settings are listed in the manual but have no field in FFF mode).
- Only settings with a field in the GUI. Dialog-only settings (bed shape, ramming, purging volumes, G-code substitutions) and per-object settings are explained but not written.
- Multi-line fields (custom G-code, notes) are read-only.
- The tool works on the open project only: it does not save, export or slice unless the user confirms the matching menu command.
- One PrusaSlicer instance is assumed; with several, the first main window found is used.
- GUI automation depends on PrusaSlicer's window structure; a major PrusaSlicer GUI change can require code updates (section 7 lists the assumptions).

**Known issues**

| Issue | Impact | Mitigation |
| --- | --- | --- |
| OCR misspellings in list entries ("CF10" read as "CFIO", "Apollo X" as "A o I I O X") | Names shown by `list_presets` can differ slightly | Fuzzy matching with o/0 and i/l/1 folding; ambiguity refused |
| Extra PrusaSlicer windows with a title (e.g. upload queue, shape gallery) count as a dialog | Input stops although no question is asked | Errs on the safe side; close the window and retry |
| Index rebuild takes 25-30 s and visibly switches tabs | Short wait on first use or after an update | Runs once per PrusaSlicer version; view restored afterwards |
| Checkbox state from colour | A theme or colour change in PrusaSlicer would break detection | Threshold is size- and DPI-independent; covered by the test suite |
| Fallback wheel stepping for choices | Passes intermediate values if the list cannot be opened | Used only when list + OCR fail; guard checks after every step |

**Retraction, shrinkage and problem mode (2.6.2)**

Retraction: PrusaSlicer has no retraction per height. The two posts are sliced normally, then `set_retractions()` scales every retraction inside a section. A retraction with wipe consists of several `E-` moves; `retraction_events()` groups them with the move that gives the filament back. Start and end G-code and the foot stay as they are. The finished file is measured again: length per section, and the printed filament must be the same as before. Default: seven sections in 0.2 mm steps from one step below the current value, at most 2.5 mm for direct drive.

Shrinkage: an L with 15 mm arms. Long minus short measure cancels the constant error of the walls (`shrinkage_from()`). Every measured face is at least 15 mm high (the slider of a caliper needs about 5 mm above the table), with 25 mm or more free beside the 20 mm blocks. Bottom edges and corners are chamfered. Blocks that do not fit the 15 mm posts by more than 0.08 mm are replaced by the posts. The range assumes +-0.04 mm per reading; a compensation is recommended only if the whole range is above 0. The sliced outline is checked against the targets before the file is kept. Since 2.6.3 the result names a printable measuring plan (`measuring_plan()`, `docs/Shrinkage_Test_Measuring_Plan.pdf`), drawn for the default size of 140 / 120 mm; for other sizes a note gives the targets that differ.

Problem mode: `PROBLEM_TESTS` links a defect to the calibration tests that find the value; `diagnose_print` returns them as `tests`.

**Optional companion: Windows-MCP**

SliceMate does not call or need it. Claude uses it beside SliceMate for files, programs and updates (tested with 0.9.1). It has full access to the PC and can see the notification with the one-time print code, so the code is then a reminder, not a barrier. Setup and notes: README.

**Learning mode (2.6.1)**

`Slicer.show()` finds the field with `locate()`, raises the PrusaSlicer window without activating it (topmost and back), scrolls the page with `WM_VSCROLL` until the field is visible (`into_view()`) and starts a `SettingFrame`. The frame is a layered, click-through, never activated window whose region is a ring, so the inside is a real hole. It has its own thread and message loop, checks the position every 50 ms, hides while another program covers the field, and blinks (0.4 s on, 0.2 s off), closes after 5 s (3-60 s possible), on a page change or when a new frame is shown.

`frame_box()` computes the box: labels and units are painted by PrusaSlicer and are no windows, so the box runs from the start of the line (or the previous field in it) to the field plus the width of the unit text. If the GUI mode hides the setting, nothing is switched: the result names the mode it needs (`switch_mode=true` switches it and leaves it so).

**Version history**

| Version | Changes |
| --- | --- |
| 2.8.12 | `TIPS_NOT` |
| 2.8.11 | `calib_before` (`CALIB_BEFORE`, `before_printing`), `PREVIEWS` / `preview_check` (`outdated_preview`), `project_wishes` (project_wishes.json), `visible_paint`, tips for PETG / PCTG / FLEX (`TIPS_*`), `TOOLS_SMALL` |
| 2.8.10 | Page: `track` (the real position is followed along the lines of the file), `piece`, `hear` (clocks of printer and PC); the watcher sends positions and place in the file together |
| 2.8.9 | `WarpCheck` (`WARP_*`): lower edge of the part against the bed, ends compared with the middle; `warp.jsonl`, `warp_*.jpg` per run, `[warp] use` |
| 2.8.8 | `FineDetail` (`FINE_*`), `file_place` (metric `sdpos`), `steered` on the page, places of the lines behind the data in `paths.bin` (`facts.places`), `page_show`, `ShapeCheck.catch_up` |
| 2.8.7 | `camera_model`, `ShapeCheck` (shadow of the print file on the bed against the free bed seen, `SHAPE_*`), `shape.jsonl` per run, `[expect] use` |
| 2.8.6 | `InspectKeeper`, `inspect_pythons`, `inspect_launch`: the inspection starts reliably and is kept running; position of the nozzle in `frames.jsonl` and `nozzle.jsonl` |
| 2.8.5 | `strength_tip`, `tips_loop`: tips for a strong print preset (see README) |
| 2.8.4 | `print_started`: progress without a remaining time is not a start |
| 2.8.3 | `job_file` (size 0 in the job: asks the file until its size is stable, `OUTLINE_TRIES`, `OUTLINE_PAUSE_S`), `print_started` (nozzle target of 170 or less = warm-up), `OUTLINE_BEGUN` |
| 2.8.2 | `MidAirRule` (grid `MID_AIR_MM`, rows as big integers), `BedCheck`, `bed_learn`, `bed_files` (pictures in `watch\bed`), `view_eye`; browser `aim`, `spotEye`, `locked` |
| 2.8.1 | `nozzle_points` (metrics packet to positions), `NozzleFeed` (UDP 127.0.0.1, page port + 1), page address `/nozzle` (server-sent events), browser `where` with `LAG`; fallback `follower` |
| 2.8.0 | `preset_first` accepts every preset of the user's own (`lines`), `preset_warning`, `filament_preset_update(check=...)`, `calibration_finish` without `name` changes the existing preset; 95 tools |
| 2.7.24 | `calib_status_get`, `calib_status_text`, `calib_status_of`, `calib_status_mark`, `calib_status_add`; `filament_preset_update(status=...)`; 95 tools |
| 2.7.23 | `paths.bin`: last byte of a line = speed in mm/s; page `follower` runs on time instead of length; 95 tools |
| 2.7.22 | `view_size` in `VIEW_RANGE`; 95 tools |
| 2.7.21 | `view_angles`, `view_save` (POST `/view`), `user_settings_write` (keeps comments), limits `VIEW_RANGE`; 95 tools |
| 2.7.20 | `ValueGuard`, `guard_loop` (own process `--guard`, reads only `state.json`), limits `GUARD_*`; 95 tools |
| 2.7.19 | Slider styles for Firefox (`::-moz-range-*`); 95 tools |
| 2.7.18 | `paths_of` (16 bytes per line, printing order, `paths.bin`), WebGL 2 view with one instanced bar per line, drawn only on changes; `print_events`, `print_history`, `/history`, `/run/<id>/...`; request bodies are read before a refusal; 95 tools |
| 2.7.17 | `LiveVideo`: second camera connection of the page process, JPEG pictures as multipart stream at `/live.mjpg`; 95 tools |
| 2.7.16 | `inspect_area`, `in_area`: a find counts when its middle lies in the polygon; the best find inside is used even if one outside scores higher; 95 tools |
| 2.7.15 | Live page on one screen from 1200 x 700 (style block for wide windows); 95 tools |
| 2.7.14 | Object on the live page: helper process `--outline`, `outline_of` (front view as bit rows, 0.25 mm, up to 240 bands), `bgcode_blocks` / `heatshrink_decode` / `meatpack_decode`, `print_object` (layer = lowest of the last three heights), `sent.json`, `fetch_print_file`; 95 tools |
| 2.7.13 | `started` in the page script: print temperature and z below 5 mm, or progress above 0; 95 tools |
| 2.7.12 | Temperature chart with fixed scales (`LEFT`, `RIGHT` in the page script), chamber on the right; 95 tools |
| 2.7.11 | Shrinkage test with the compensation of the preset: `shrinkage_from` uses the sizes measured in the G-code; 95 tools |
| 2.7.10 | One temperature chart, three fans, printer metrics; 95 tools |
| 2.7.9 | Shrinkage compensation for slices without the window; 95 tools |
| 2.7.8 | Live page in the style of PrusaPATuner, only new pictures; 95 tools |
| 2.7.7 | Live page redesigned, temperature curves, more printer values; 95 tools |
| 2.7.6 | Live page, time-lapse, phone alarm (ntfy), verdicts; 95 tools |
| 2.7.5 | Experimental spaghetti detector on the watcher's pictures; 95 tools |
| 2.7.4 | Print watcher `print_watch`, `slicemate.ini`, choice of the graphics card; 95 tools |
| 2.7.3 | Preset first: `calibration_preset` (own preset from a base filament and the data sheet, version 0.1.0), results written into it step by step, `calibration_finish` makes it 1.0.0; 94 tools |
| 2.7.2 | Flow blocks: `calibration_build` kind `flow_blocks` (thick blocks on rafts, printed one after another, 5 % steps, fine run with `step=2`); 93 tools |
| 2.7.1 | Feedback insights (`print_feedback_insights`), stand check in `printability_check`, `plate_fill`, strength by level and load in `profile_recommend`; 93 tools |
| 2.6.5 | PATuner results (`patuner_results`), first layer test, calibration report, same filament in a new colour (`like`); 91 tools |
| 2.6.4 | Clear message when PrusaSlicer is not set to English, PrusaSlicer 2.9.8 pinned in the install steps, measuring plan v1.0.1, README corrections; 89 tools |
| 2.6.3 | Measuring plan (PDF) for the shrinkage test; 89 tools |
| 2.6.2 | Retraction and shrinkage tests, problem mode; 89 tools |
| 2.6.1 | Learning mode `show_setting`: frame around a setting; 89 tools |
| 2.6.0 | Flow calibration with tiles; 88 tools |
| 2.5.2 | Line test for pressure advance, standard in the guided calibration; 88 tools |
| 2.5.1 | Single tests, pressure advance range by nozzle, differences between project and saved preset; 88 tools |
| 2.5.0 | Pressure advance tower, guided calibration (`calibration_cycle`, `calibration_result`, `calibration_finish`); 88 tools |
| 2.4.0 | MCPB bundle for Claude Desktop, data folder `SLICEMATE_DATA`; 85 tools |
| 2.3.1 | printables\_download reports Printables' browser check clearly (`blocked`, model link); live test accepts it; 85 tools |
| 2.3.0 | compare\_variants restore fix, calibration tests, series planner, project\_open, reference for 2.9.8; 85 tools |
| 2.2.0 | model\_cut, model\_split, spool tracking (4 tools, preflight check), filament\_preset\_create; 80 tools |
| 2.1.0 | project\_edit (paint, settings, per-object settings in a project copy), model\_image (backlog #42); layer\_ranges\_project counts objects, not copies; 73 tools |
| 2.0.1 | Developer comments, no code change (syntax tree without docstrings identical): DEVELOPER GUIDE in the script header, an introduction for every module and Slicer section, more inline comments; Slicer section headings restored in the class; folder renamed to SliceMate-mcp |
| 2.0.0 | Renamed to SliceMate-mcp (formerly PrusaSlicer Live MCP): script slicemate\_mcp.py, MCP server name slicemate (Claude app config key and tool prefix change, hence a major version); no functional change. Older entries and sections still use the former name |
| 1.39.2 | Fix found by T7 (real 5.3 MB upload with start, printed): printer\_upload showed 'no risk report yet' although the preflight had just run it; the risk state is now read after the preflight |
| 1.39.1 | Cleanup: all module-level constants at the top of the script (user settings first), power per filament type configurable (POWER\_W), numbers independent of regional settings (decimal comma accepted, always written to PrusaSlicer with a point) |
| 1.39.0 | Cost per print incl. electricity (print\_cost, backlog #41): PRICE\_KWH = 0.339 and POWER\_W as script variables under USER SETTINGS; compare\_variants uses PRICE\_KWH by default; 71 tools |
| 1.38.0 | Height ranges / variable layer height (layer\_ranges\_project, backlog #40): written into a copy of the project .3mf in PrusaSlicer's own format; headless slice checks the heights; 70 tools |
| 1.37.0 | Printability check (printability\_check, backlog #39): thin walls and small islands from mesh cuts by an interval-based morphological opening, no packages; screenshot reports a single-colour 3D canvas; 69 tools |
| 1.36.0 | Layer picture from the G-code (gcode\_layer\_image, backlog #38): one layer drawn top-down in PrusaSlicer's preview colours, arcs as curves, layer below in grey, no GUI; 68 tools |
| 1.35.0 | Verified slicing (backlog #37): every slice\_file / plate\_build G-code is checked against the request and the forced values; a gap makes the result ok: false; new gcode\_verify for any export; 67 tools |
| 1.34.0 | Profile recommendation by purpose (profile\_recommend, backlog #36): fixed purpose table with reasons, your presets first, system profiles for the exact printer variant, preset family by closest layer height, live values compared; proposal only; 66 tools |
| 1.33.1 | Object list fix: Windows OCR reported a text angle on the selection-fixed image and gave rectangles in the deskewed frame, so two selected objects looked indented; rectangles are rotated back (unskew\_rect) |
| 1.33.0 | Check before printing (print\_preflight, backlog #35): printer idle, filament and nozzle on the printer match the file, risk report without high findings; printer\_upload with start stops on a block unless override\_preflight=true; offline test with a simulated printer, GUI-free live group; 65 tools |
| 1.32.0 | Printables (printables\_search, printables\_model, printables\_download, backlog #24): unofficial GraphQL API with urllib only; downloads only for free models, plan first, confirm after the user's OK; GUI-free live test groups run without PrusaSlicer; 64 tools |
| 1.31.3 | Orientation fix: 'largest flat face down' had two sign errors; T2 passed (tilted box rotated flat, Undo restored it) |
| 1.31.2 | Object list fixes: layer rows not read as objects, selected row readable in both looks, overrides with a global quick field found; T3 passed (override removed, Undo restored it) |
| 1.31.1 | T6 passed (real start 8.8 s, one process, no dialog; PrusaSlicer survived a Claude app restart); prusaslicer\_start reports job facts and survives\_app\_restart; empty session gives project null |
| 1.31.0 | Plate builder (plate\_build, CLI plate, backlog #33): own shelf packing because the 2.9.7 CLI crashes on --merge with arranging; project 3MF with copies as build items and the complete config; optional headless slice with --dont-arrange; 61 tools |
| 1.30.0 | Slicing files without the GUI (slice\_file, slice\_file\_status, CLI slicefile, backlog #25): prusa-slicer-console with a temporary data folder, post\_process emptied, binary\_gcode = 0; 60 tools |
| 1.29.0 | Filament database (filament\_search, CLI filaments, backlog #23) from PrusaSlicer's vendor bundles and user presets; 58 tools |
| 1.28.0 | Print file inspection (inspect\_print\_file, CLI inspect, backlog #31); risk report result kept per exact file version, shown by the inspection and the upload confirmation; 57 tools; full suite on 1.27.0: 222/222 |
| 1.27.0 | .ini profiles (ini\_profile, ini\_profile\_list, CLI ini, backlog #22): always a complete config, validated by prusa-slicer-console --load / --save; 56 tools |
| 1.26.0 | Print defect diagnosis (diagnose\_print, CLI diagnose, backlog #21): 13 defects, live values incl. active filament overrides, proposed batch never applied; 54 tools |
| 1.25.0 | Risk report: bridges rated by free span over the layer below, not line length (internal bridges over sparse infill are 'Bridge infill' too); reindeer false positive (118.6 mm) gone |
| 1.24.3 | slice() polls the Sliced Info box (max 120 s) instead of a fixed 0.8 s wait; test fix in compare restore. Found by the session-start full run (183/189) |
| 1.24.2 | One-time codes: Windows notification switches checked first (global, group policy, Windows PowerShell); no code while one is off, a failed toast withdraws the code (T1 bug) |
| 1.24.1 | Newest export: latest\_gcode() also searches gcode\_folders from prusalink.json (recursive), PrusaSlicer.ini last\_output\_path can be stale; live risk / metrics tests skip exports without layer markers. Found by the full run (179/187, all failures analysed) |
| 1.24.0 | Uploads: size-based timeout, background upload over 1 MB, file list checked on errors, new printer\_upload\_status; 53 tools |
| 1.23.1 | prusaslicer\_start only on demand: allowed only for tasks that need PrusaSlicer; nothing starts it automatically (offline test) |
| 1.23.0 | prusaslicer\_start (CLI start): starts PrusaSlicer only if it is not running, always without a project, detached from the MCP server; 52 tools |
| 1.22.1 | Toolpath metrics apply used\_filament\_compensation (CORE One 0.95): filament equals PrusaSlicer's statistics; raw E as gcode\_e\_m (T5 solved) |
| 1.22.0 | Fast snapshots via the preset page cache (clean pages reused per preset identity, orange pages read live): 33.7 s to 10.8 s; full option |
| 1.21.0 | Toolpath metrics (gcode\_toolpath\_metrics, CLI metrics) on the shared G-code scan; fix: unretracts no longer counted as material; 51 tools |
| 1.20.0 | Stricter printer control: printer\_control switch (default off) + one-time code per action shown as a Windows notification, bound to the action, 5 min, single use; CLI trusted; full suite 168/168 |
| 1.19.0 | Move / scale / size objects (object\_transform, CLI transform); menu item states refreshed via WM\_INITMENUPOPUP; test\_live.py --allow-dirty; 50 tools |
| 1.18.0 | Reset a setting to the saved preset (reset\_setting, CLI reset) via PrusaSlicer's back arrow; shared icon-zone helper; test\_live.py --only; 49 tools |
| 1.17.0 | G-code risk report (gcode\_risk\_report, CLI risk): streaming parser with arcs, M82/M83, G92; six rules; fix: bgcode check read the whole file; 48 tools, 130 tests |
| 1.16.0 | Printer camera snapshot (printer\_camera, CLI cam) via ffmpeg + RTSP: no shell, no window, closed stdin, RTSP-only whitelist, WinGet fallback; 47 tools, 114 tests |
| 1.15.0 | Per-object overrides live (list, change, remove); OCR reads selected list rows; fixed indent levels in the object list; fix: global get / set never use Plater fields; 46 tools, 104 tests |
| 1.14.0 | Mesh analysis and orientation suggestion from the saved .3mf (pure Python); per-object settings (read only); real printer upload and delete verified; printer file list newest first; clear "file busy" message; 43 tools, 101 tests |
| 1.13.0 | Print monitoring (`printer_wait`); project backups; self-check; print feedback store; real printer status verified; 40 tools, 95 tests |
| 1.12.0 | Variant comparison; screenshots; PrusaLink upload and job control (confirmation required); G-code post-processing; fix: PrusaLink tools no longer shadow their module functions; 34 tools, 85 tests |
| 1.11.0 | Preset changes from the field icons; automatic Expert mode for hidden settings; recipes (incl. from snapshot); plater objects; PrusaLink printer status; 28 tools, 72 tests |
| 1.10.0 | Slice and read results (time, filament, weight, cost); snapshots with diff and restore; dependency-ordered batches with dialog pre-check; dialog guard ignores untitled windows without buttons; 60 tests |
| 1.9.0 | Full code documentation, self-describing JSON files (`_about`), commented and parameterized manual builder, README |
| 1.8.1 | 5-line preview for multi-line fields, DPI-scaled preset field detection, cached OCR engine |
| 1.8.0 | Code review fixes (section 8), GUI lock, atomic index, view restore, version warning, test suite |
| 1.7.x | Manual with official definitions, dependency rules and notes; greyed-out refusal; manual and index consistency; menu bar |
| 1.0 to 1.6 | Live text, checkbox and choice writes; presets via OCR; multi-monitor and mixed DPI; dialog guard; persistent settings index; graceful "not running" handling |
