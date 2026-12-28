# SliceMate-mcp v2.8.12 for PrusaSlicer

A local MCP server that lets Claude read and change settings **live in the project currently open in [PrusaSlicer 2.9.8](https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.8)** on Windows. It also switches presets and runs menu commands, with a reference manual for every setting.

- No cloud service. Settings are changed in the running PrusaSlicer window with Win32 messages, not in preset files. Preset files are written in two cases only: a new filament preset when you ask for one, and the filament preset you calibrate (the file from before is kept). System presets are never changed.
- The real mouse and keyboard focus are never touched.
- Every change is read back. Greyed-out and G-code fields are refused. PrusaSlicer dialogs are never answered by the MCP.

**New since 2.7.3: SliceMate watches your print.** Say "Watch my print" and it looks at the camera of the printer until the part is done:

- **Spaghetti detection:** finds failed prints in the camera picture on your own graphics card and tells you on the PC and on your phone, with the marked picture. The failure detection model is [Obico's](https://github.com/TheSpaghettiDetective/obico-server); you download it once, see [Spaghetti detection](#spaghetti-detection-experimental).
- **Live page** in your browser: live video, the model growing line by line in 3D, temperatures, fans, finish time, alarms and a time-lapse at the end.
- **Alarms** for fans, temperatures and printer state, and for a corner that lifts (needs a measured camera).

It only watches: it never pauses, stops or changes a print. All of it is experimental, and no alarm is no proof of a good print.

![Live page of SliceMate in Firefox during a print: camera, 3D model, progress, temperatures, fans, spaghetti detector and events](docs/live-page.png)

*The live page during a real print. The spaghetti alarm at the bottom right was a false one (fine lettering in the part), and one click on "False alarm" says so. The "part gone or moved" line is a silent test that was wrong here, too.*

Tested with PrusaSlicer 2.9.8 (English) & Prusa CORE One+ Gen2 on Windows 11, on monitors with 144 and 216 DPI. Other printers and Windows setups are untested.

**PrusaSlicer must be set to English** (Configuration > Language). SliceMate finds buttons and settings by their English texts; in another language it stops with a clear message.

> **Unofficial community project.** Not affiliated with or endorsed by Prusa Research or Anthropic. PrusaSlicer, PrusaLink, Printables and CORE One belong to Prusa Research, Claude belongs to Anthropic. The code was written with Anthropic Claude, using the models "Opus" and "Fable". Use it at your own risk, and stay near the printer when you start a print through it.

## How to install

Install everything from an **elevated Command Prompt (CMD)**: press the Windows key, type `cmd`, press **Ctrl+Shift+Enter** and confirm with Yes. The title bar must say "Administrator". Use your own Windows account; it needs admin rights.

**1. Install or update the programs.** Run these commands one after the other. Close PrusaSlicer if it opens after the installation.

```bat
winget install --id Prusa3D.PrusaSlicer -e --version 2.9.8
winget install --id astral-sh.uv -e
winget install --id Anthropic.Claude -e
```

SliceMate is made for PrusaSlicer 2.9.8, so the first command installs exactly that version; PrusaSlicer 3.0 is not supported yet. Set PrusaSlicer to English: Configuration > Language (the second-last menu), then restart it.

uv or Claude already installed? The same commands update them. Leave out the last one if your Claude app comes from the Microsoft Store. You don't need to install Python: [uv](https://docs.astral.sh/uv/) uses the one you have or downloads a suitable version.

**2. Check uv.** Close the window and open a new elevated Command Prompt, so that Windows finds uv:

```bat
uv --version
```

**3. Download SliceMate:**

```bat
curl.exe -L -o "%USERPROFILE%\Downloads\SliceMate-mcp.mcpb" https://github.com/gitCyrano5623/SliceMate-mcp/raw/main/mcpb/SliceMate-mcp.mcpb
```

You can close the Command Prompt now. Start Claude and PrusaSlicer as usual, not as administrator.

**4. Install it in Claude Desktop.** Quit Claude completely (also in the tray next to the clock) and start it again. Go to Settings > Extensions > Advanced settings > Install Extension and choose the file from your Downloads folder. The first start downloads the dependencies and can take a minute.

**5. Try it.** Open a project in PrusaSlicer and ask Claude: "Which settings differ from my preset?" or "Show me where the seam position is."

**Update SliceMate:** repeat steps 3 and 4. Your files (snapshots, recipes, `prusalink.json` ...) are in the folder `SliceMate` in your user folder and stay there.

If the bundle does not start, use the manual setup and please open an issue. Use either the bundle or the manual setup, not both.

<details>
<summary><b>Manual setup (without the bundle)</b></summary>

Do steps 1 and 2 first. Then, in the elevated Command Prompt:

```bat
winget install --id Git.Git -e
```

Close the window and open a new elevated Command Prompt:

```bat
git clone https://github.com/gitCyrano5623/SliceMate-mcp.git "%USERPROFILE%\SliceMate-mcp"
cd /d "%USERPROFILE%\SliceMate-mcp"
uv run slicemate_mcp.py --version
```

The last command downloads the dependencies the first time and then shows the version. Now add the server to the Claude app (see [Claude app configuration](#claude-app-configuration)) and restart the app.

Update later with:

```bat
cd /d "%USERPROFILE%\SliceMate-mcp"
git pull
```

</details>

The printer connection is optional and off by default. No telemetry. Network access happens only to your own printer / camera when configured, to Printables.com when you use those tools, and to the ntfy server if you set up phone alarms (message and picture). uv downloads the Python packages from PyPI on first use.

## Files

| File | Purpose | Edited by |
|---|---|---|
| `slicemate_mcp.py` | The server (single file). Its header holds the code map, design rules and extension guide. | hand |
| `settings_index.json` | Cache: setting key -> tab + page. Rebuilt automatically, safe to delete. | the server |
| `preset_cache.json` | Cache for fast snapshots: values of pages that equal the saved preset, per preset identity. Safe to delete | the server |
| `snapshots/` | Saved value snapshots, one JSON per name (`snapshot_save`) | the server |
| `backups/` | Project backups: copies of the saved `.3mf` (`project_backup`) | the server |
| `print_feedback.jsonl` | Print results, one JSON line each (`print_feedback_save`) | the server |
| `downloads\printables\` | Files from `printables_download` (on request), one folder per model | the server |
| `slices/` | G-code from `slice_file`, project copies from `project_edit` / `layer_ranges_project`, plates (`.3mf`, optional `.gcode`) from `plate_build`; new name per run | the server |
| `profiles/` | Generated PrusaSlicer `.ini` files (`ini_profile`); you load them in PrusaSlicer | the server |
| `calibration/` | Test G-codes with their step lists (`.json`), running calibrations in `sessions/`, reports in `reports/`, what `calibration_preset` was given in `presets/` and the preset files from before each change in `presets/versions/` | the server |
| `models/` | Parts from `model_cut` / `model_split`, one folder per run | the server |
| `spools.json` | Tracked spools (`spools.json.bak` = version before the last change) | the server |
| `recipes/` | Named value sets, one JSON per name (`recipe_save`); `strong-part` included | server / hand |
| `prusalink.json` | Optional: printer address for the printer tools, `camera_rtsp` for `printer_camera`, `gcode_folders` (folders searched recursively for the newest export) (no password; that lives in the Windows Credential Manager) | you |
| `prusaslicer_manual.json` | Reference per setting (definitions, dependencies, GUI location, notes). | `manual_builder/` |
| `test_live.py` | Offline + live reversible tests | hand |
| `manual_builder/` | Scripts that generate the manual from the PrusaSlicer sources | hand |
| `previews/` | Layer pictures (`gcode_layer_image`) and model pictures (`model_image`) | the server |
| `watch/` | Print watcher: one folder with pictures per watched print | the server |
| `slicemate.ini` | Optional: settings of this PC (graphics card, watcher, spaghetti detection, phone, live page); private, never publish it | you |
| `camera_model.json` | Optional: the measured camera of this PC, for the warping alarm; SliceMate cannot create it yet | you |
| `project_wishes.json` | Visible faces and purpose, remembered per project | the server |
| `models/obico/model.onnx` | Optional: Obico's model for the spaghetti detection (not included) | you |
| `screenshots/` | Last screenshot per view and `camera.png` (last camera frame) | the server |
| `docs/` | Technical documentation (Markdown), measuring plan of the shrinkage test (PDF), picture of the live page (PNG) | hand |
| `mcpb/` | The bundle `SliceMate-mcp.mcpb`, its manifest and `pyproject.toml` | hand |

By default all these files are next to the script. The environment variable `SLICEMATE_DATA` moves the files written by the server and `prusalink.json` to another folder; the bundle sets it to `SliceMate` in your user folder.

`settings_index.json`, `prusaslicer_manual.json` and the recipes start with an `_about` section that explains their fields. JSON allows no comments, so the code simply ignores `_about`.

## Requirements

- Windows 11 26H2, 64-bit; PrusaSlicer 2.9.8, interface language English (Multilingual Support possible - based on demand).
- Python 3.11 or newer, 64-bit (tested with 3.14). You don't have to install it yourself: uv uses an installed version or downloads a suitable one.
- [uv](https://docs.astral.sh/uv/) installed (tested with 0.14.0). The dependencies are declared in the script header (PEP 723), and uv installs them on first start:
  - `mcp>=1.2,<2` (tested with 1.30.0): mcp 2.x removed `FastMCP`.
  - `winrt-runtime`, `winrt-Windows.Foundation`, `winrt-Windows.Foundation.Collections`, `winrt-Windows.Media.Ocr`, `winrt-Windows.Graphics.Imaging`, `winrt-Windows.Storage.Streams`, `winrt-Windows.Globalization`: access to Windows OCR, which is built into Windows (tested with winrt-runtime 4.2.1). An OCR language must be installed; English or German both work.
- Optional, for `printer_camera` and the print watcher: [FFmpeg](https://ffmpeg.org/) (tested with 9.1, `winget install Gyan.FFmpeg`). Found on PATH or in the WinGet folder.
- Optional, for the print watcher: the [PrusaLink setup](#prusalink-setup-printer_status) and the [printer camera](#printer-camera-printer_camera).
- Optional, only for the spaghetti detection and the warping alarm. uv downloads these packages when a watch starts for the first time; the server itself does not load them:
  - `onnxruntime-directml==1.24.4`: runs the model on the graphics card (DirectML, any DirectX 12 card) or on the processor.
  - `pillow`, `numpy`: work with the camera pictures.
  - Obico's failure detection model (202 MB), which you download yourself.
- Optional, for alarms on the phone: the [ntfy](https://ntfy.sh) app (Android, iOS).

### Recommended companion: Windows-MCP (optional)

SliceMate works on its own. Together with [Windows-MCP](https://github.com/cursortouch/windows-mcp) (MIT, by CursorTouch; tested with 0.9.1) Claude can also do the work around the slicer:

- edit preset files, notes and scripts directly, with a backup
- read exports and measurement files, start and restart programs
- update SliceMate and run its tests

Good to know before you install it:

- It gives Claude **full access to your PC** (PowerShell, files, mouse, keyboard), far more than SliceMate itself. Install it only if you want that, and keep the permission prompts of the Claude app on.
- It can see the screen, including the Windows notification with SliceMate's one-time print code. With it, the code is a reminder to you, no longer a technical barrier.
- It sends anonymous usage data by default; `ANONYMIZED_TELEMETRY=false` switches that off.

### Recommended companion: PrusaPATuner (optional)

For the filament calibration, [PrusaPATuner](https://github.com/CNCKitchen/PrusaPATuner) (AGPL v3, by CNC Kitchen, Stefan Hermann) measures pressure advance and max volumetric flow with the nozzle load cell of the printer, instead of test prints that are judged by eye. It is a separate tool and not part of SliceMate.

Together with SliceMate:

- `patuner_results` takes pressure advance and max flow of the newest runs into the [guided filament calibration](#guided-filament-calibration) after your OK, so these two steps need no test print
- several max flow runs give their median, with a warning when they differ by more than 15 %
- experimental: printed through PATuner's Live Map, the `flow_blocks` test can be cross-checked with the nozzle force

Good to know before you install it:

- It needs a Prusa printer with a nozzle load cell. Its README lists the supported printers and the setup (PrusaLink, metrics over the network, Windows firewall).
- Its author describes it as an experimental research tool, not a finished calibration system.
- It has to run on the same PC as SliceMate (address `PATUNER_URL` in the script header). SliceMate only reads its saved results and never starts a measurement; every measurement is started by you in PATuner.
- Tested with a locally adapted copy based on PATuner 0.1.0 and a Prusa CORE One+. Other versions may name their results differently.

## Claude app configuration

The Microsoft Store version of the Claude app reads this config file:
`%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json`.
The classic installer uses `%APPDATA%\Claude\claude_desktop_config.json` instead.

```json
{
  "mcpServers": {
    "slicemate": {
      "command": "uv",
      "args": ["run", "C:\\path\\to\\SliceMate-mcp\\slicemate_mcp.py"]
    }
  }
}
```

Restart the Claude app after every code change. The server log is at
`%LOCALAPPDATA%\Claude\Logs\mcp-server-slicemate.log`.

## Tools

| Tool | What it does |
|---|---|
| `prusaslicer_start` | Only when a task needs PrusaSlicer (never automatic, never just to check): make sure PrusaSlicer runs: if it runs, only its status; if not, start it **without a project** and wait for the window (startup dialogs are reported, never answered; the new window may take the focus once) |
| `prusaslicer_status` | Running? Project, unsaved changes, page shown, DPI, version check |
| `get_setting` / `set_setting` | Read / write one key, with read-back; `dry_run` changes nothing |
| `set_settings` | Batch in dependency order (controllers first; dependents first when a controller is switched off). Known warning dialogs are checked first: if one would appear, nothing is written (`ignore_warnings=true` to proceed) |
| `slice_and_report` / `read_slice_info` | Slice ("Slice now") and read time (normal/stealth, seconds), filament m / mm³ / g (incl. spool), cost |
| `snapshot_save` / `snapshot_list` / `snapshot_diff` / `snapshot_restore` | Save all values, compare with live or another snapshot, undo in dependency order. Pages equal to the saved preset come from `preset_cache.json`: ~11 s instead of ~34 s once filled; `full=true` reads every page |
| `preset_changes` | Every value that differs from the saved preset (orange back arrow), optionally also from the system preset (orange lock); only pages marked orange are opened (~8 s) |
| `reset_setting` | One setting back to the saved preset value with PrusaSlicer's own orange back arrow (posted click), before / after / ok; `dry_run` only reports. Greyed-out and G-code fields refused |
| `gui_mode` | Read / set Beginner, Normal, Expert; get/set switch up automatically for hidden settings and back |
| `recipe_list` / `recipe_save` / `recipe_apply` | Named value sets; save from values or from "changes since snapshot X"; apply as a batch (dry run by default) |
| `plater_objects` | Object list (OCR) with parts/modifiers, selected object's position, rotation, scale, size, volume, facets, mesh errors |
| `object_transform` | Move (X / Y), scale (%) or resize (mm) an object via the Object manipulation fields; `confirm=true` needed, every axis read back; Z position never set; undo with Edit > Undo |
| `printer_status` | PrusaLink: state, nozzle/bed/chamber temperatures, job progress, remaining time, file (needs `prusalink.json`) |
| `compare_variants` | Slice several setting variants; time, weight, cost (+ electricity with `power_w`, `price_kwh`) and deltas vs. the current settings; originals restored |
| `screenshot` | Picture of the 3D view, the sliced preview or the whole window (background capture, PNG; also saved in `screenshots/`) |
| `printer_files` / `printer_upload` / `printer_control` | PrusaLink: list files, upload G-code (newest export by default, optional start), start / pause / resume / stop / delete. Actions need `"printer_control": true` in `prusalink.json`, `confirm=true` and a one-time code from a Windows notification (see below) |
| `printer_camera` | One frame of the printer camera (Buddy3D, RTSP) as PNG, ~3 s, also saved as `screenshots/camera.png`; read only |
| `print_watch` | Print watcher: a background program saves a camera picture every few seconds during a print (start / status / stop); ends by itself; read only. Also: spaghetti detection, warping and value alarms, live page, time-lapse, phone test, verdicts on alarms |
| `print_preflight` | Checks before printing: printer idle, printer filament (PrusaLink material) = the file's `filament_type`, printer nozzle = the file's `nozzle_diameter`, risk report of exactly this file version without high findings (run on the spot if missing). Each check pass / warn / block / unknown. `printer_upload(start=True)` runs it before the confirmation and stops on a block unless `override_preflight=true`. Read only |
| `printer_upload_status` | State of uploads (uploading / done / failed, duration, KB/s, HTTP status); files over 1 MB upload in the background. Read only |
| `printer_wait` | Watch the printer until its state changes or the job ends (finished, stopped, error, attention), max 30 min per call |
| `project_backup` / `backup_list` | Copy of the saved `.3mf` with timestamp + settings snapshot; saving first only with `confirm=true` |
| `self_check` | Tests every GUI assumption (tabs, trees, tooltips, presets, checkbox, choice, menu, mode, OCR, slice button); use after updates |
| `print_feedback_save` / `print_feedback_list` | Record print results (ratings 1-5, issues, notes) with presets and key settings; search them later |
| `print_feedback_insights` | What your own saved print ratings show for a filament (and printer): mean rating, weakest area, issues seen more than once, setting values with clearly better or worse ratings, trend. Local arithmetic, no AI; `print_preflight` warns when the last prints with this filament went wrong |
| `mesh_analysis` | Geometry of the saved project: size, volume, surface, bed contact, overhangs vs. the support threshold, support volume estimate, stability, open edges, hints |
| `orientation_suggest` | Ranks current, 6 faces down and largest flat face down by support volume, height, bed contact; `apply=true` + `confirm=true` rotates (single object) |
| `slice_file` / `slice_file_status` | Slice a model file (.stl / .3mf / .obj / .step) **without the GUI** with PrusaSlicer's own CLI: config from an export, a `.3mf`, an `.ini` or a `profiles/` name, plus changes in GUI notation, copies, scale, Z rotation. Isolated (temporary data folder, so the running PrusaSlicer and its single-instance setting are not involved), post-process scripts never run, ASCII forced; output in `slices/`. Runs longer than ~100 s continue in the background Without `config` the settings come from the presets selected in PrusaSlicer (print, filament, printer), not from the newest export. |
| `printables_search` | Search models on Printables.com (unofficial web API, read only): name, link, author, likes, downloads, makes, rating, license, category, tags, image, paid / club flag; sort `best_match` / `popular` / `rating` / `latest` / `makes_count`; `free_only`; NSFW hidden by default |
| `printables_model` | Details of one model (id or link): summary, description text, files with size (STL / G-code / SLA / other), print data (time, pieces, weight, nozzles, layer heights, materials, printer), license, tags, images |
| `printables_download` | Files of a FREE model (default: all STL) into `downloads\printables\<id>-<name>\`. Without `confirm` only the plan (files, sizes, license); `confirm=true` only after your OK. Printables file hosts only, nothing overwritten, 500 MB limit. **Currently (December 2026) Printables asks for a browser check, so this tool usually returns `blocked: true` with the model link instead: download the files in your browser** |
| `plate_build` | Several models and copies on one bed without the GUI: `["a.stl", {"file": "b.stl", "copies": 3}]` (.stl / .3mf), packed by the MCP (rows, 6 mm gap, centred, checked against the config's bed size) and written as a project `slices/<name>.3mf` with the complete config; `export="gcode"` also slices it headless (positions kept). You open the .3mf in PrusaSlicer yourself |
| `plate_fill` | How many copies of one model fit on the bed (rows, no turning, with room for brim and skirt), and time and filament per part on the full plate against a single print, sliced headless. `slice=false` gives the count only. The full plate is kept as a project `.3mf`; nothing is opened or printed |
| `filament_search` | Filament database from PrusaSlicer's own profiles (vendor bundles with inheritance resolved, plus your filament presets): temperatures, max volumetric speed, density, cost per kg, spool weight; filter by words, material, vendor, printer variant (`COREONE HF0.4`). Read only, no GUI |
| `profile_recommend` | Recommendation by purpose (strong, outdoor, flexible, visual, draft, vase, speed; free text is matched): material with the reason, your filament presets of that type and the matching system profiles for your printer variant (Prusament first), the print preset of the right family (DRAFT / SPEED / BALANCED / STRUCTURAL) for the variant from `PrusaSlicer.ini`, key settings with a reason each; with `read_live` it marks what already fits in the open project. Proposal only: `proposed_batch` for `set_settings` after your OK For "strong": `level` (light / firm / heavy) and `load` (any, press, bend, pull, twist, impact) adapt walls, faces and infill and add advice on the orientation. |
| `print_cost` | Cost of one print from a G-code (newest export by default), read only: filament (grams x the profile's cost per kg) + electricity (average power x estimated print time x price per kWh). Price default: `PRICE_KWH` in the script (0.339 EUR = 33.9 ct incl. VAT); power default: `POWER_W` per filament type in the script (PLA 90 W and ABS 110 W from Prusa, the others MCP estimates; `POWER_W_OTHER` for unlisted types) |
| `layer_ranges_project` | Height ranges (e.g. 0-2 mm at 0.1 mm layer height and 40 % infill) and / or a variable layer height profile (`[[z, h], ...]`) for one object, written into a NEW COPY of the project .3mf in `slices\` in PrusaSlicer's own format; the open project is never changed or opened (the GUI way needs clicks). Only settings PrusaSlicer allows in a range (layers, infill, ironing, fuzzy skin, extrusion width), no overlaps, layer heights within the printer's limits. `slice=true` slices the copy headless and checks the layer heights per range. You open the copy yourself |
| `project_edit` | Paint supports, seam or fuzzy skin, change project settings and add per-object settings, written into a NEW COPY of the project .3mf in `slices\`; the open project is never changed or opened. Paint regions combine `x` / `y` / `z` ranges on the plate (mm), `facing` (front, back, left, right, up, down or a direction, with `angle`), `overhang` (degrees) and `all`; modes enforce / block / clear (fuzzy skin: on / clear); existing paint outside the region is kept. All requests are checked first: one error and nothing is written. `slice=true` slices the copy headless and verifies the settings. You open the copy yourself |
| `model_image` | Picture of an .stl / project .3mf without the GUI (iso, iso_back, front, back, left, right, top, bottom), one object or all, painted areas in colour (supports blue / red, seam green / orange, fuzzy skin purple); for checking a `project_edit` copy. Read only |
| `model_cut` | Cut a model across x, y or z at positions (mm from the lower side) or into equal parts, e.g. for parts bigger than the bed. Optional pin holes for gluing, placed only where enough solid material is, plus a matching `pin.stl`. Writes new STL files to `models\<name>_cut_<time>\` after a self-check (every part closed, volumes add up); `plate=true` also packs them into a project .3mf. The original is not changed |
| `model_split` | Split a model into its unconnected bodies, one STL each (cavities stay with their body); `plate=true` as above |
| `spool_save` / `spool_list` | Track filament spools in `spools.json`: material and empty spool weight from a filament preset, remaining weight directly or from the scale (`gross_g`), one spool marked as loaded, archive for empty ones |
| `spool_check` / `spool_use` | Is a spool enough for n prints of a G-code (incl. `SPOOL_RESERVE_G`)? / Deduct finished prints. Nothing is deducted automatically. `print_preflight` warns when the loaded spool is too short (never blocks) |
| `filament_preset_create` | New filament preset in PrusaSlicer: complete copy of a user or system preset plus changes and notes. Plan first, `confirm=true` writes; checked by PrusaSlicer's CLI, never overwrites. Visible after PrusaSlicer's next start |
| `project_open` | Open a project copy written by SliceMate (`slices\`, `backups\`) in a NEW PrusaSlicer window, after your OK. Your open project stays as it is, saved or not. PrusaSlicer asks how to load the file: choose "Open as project" |
| `prusaslicer_window` | List the open PrusaSlicer windows or choose the one the tools work with (`prusaslicer_status` shows `other_windows`) |
| `calibration_build` | Ready-to-print test G-code in `calibration\`: `max_flow` (tower, 15-35 mm3/s in 2.5 steps), `temperature` (bridges, overhangs, stringing gap), `retraction` (two posts, seven retraction lengths, against hairs), `shrinkage` (L-shaped part for a caliper, X, Y and Z), `pressure_lines` (numbered lines on the bed for pressure advance, range by nozzle), `pressure_advance` (the same as a tower), `flow_tiles` (tiles with -6 to +6 % filament, no scale needed; the quick test), `flow_blocks` (the precise test for the same value: 5 mm solid blocks on rafts, printed one after another with the head clearance between them, 5 % steps, `step=2` for the fine run), `first_layer` (one-layer tiles with -10 to +10 % filament; the nozzle height is never changed) or `ironing` (up to 9 tiles, speed x flow). Uses the settings of a G-code / .3mf / .ini, refuses settings for another nozzle than the printer's, and measures every step in the finished file |
| `calibration_read` | Turns what you saw or measured (height, line, tile, section, or the caliper values of the shrinkage test) into settings; max flow with 12 % safety margin (`CALIB_MARGIN`) |
| `calibration_preset` | New filament: creates your own filament preset as a complete copy of a generic filament of the same type, with the values of the data sheet (temperatures, density ...). Plan first, `confirm=true` writes. Version 0.1.0 in its notes; its calibration then writes every result into it and ends with 1.0.0, see [below](#new-filament-the-preset-comes-first-since-273) |
| `calibration_cycle` | Guided calibration of a filament, see [below](#guided-filament-calibration): start, continue, build the next test, skip, restart. `like` = take over the results of another filament (same filament in a new colour) |
| `calibration_result` | Enter what you saw on the printed test; says what comes next and which older results no longer fit. `file` = a test you built with `calibration_build` outside the calibration and printed |
| `calibration_finish` | Results before / after and, after your OK, the final version of the filament's existing preset, checked with a sliced control print. A new preset only with `name` |
| `calibration_report` | One Markdown page per filament: values before / after, every test with its source, all readings; kept in `calibration\reports\` |
| `patuner_results` | Pressure advance and max flow from a [PrusaPATuner](https://github.com/CNCKitchen/PrusaPATuner) that runs on this PC (newest saved runs). Read only; after your OK the values go into the calibration session, so these two need no test print |
| `series_plan` | n pieces: plates, start times without night starts, filament, deadline in time or not, needed print time per plate; can wait for the running print. Read only |
| `printability_check` | Thin walls and small features before slicing, from the mesh (pure Python, read only): walls thinner than the nozzle (high, may be dropped) or than 2 x nozzle (medium, one line per side, weak), small islands; each with Z range, place (centre and box in mm) and area. Default: the open project's saved .3mf; or an .stl / .3mf; nozzle from its config Each object also gets a stand check: the angle at which it tips over (centre of mass against the area that touches the bed), with advice for tall, narrow or overhanging parts. |
| `gcode_layer_image` | Picture of one layer of a G-code (newest export by default) drawn from its toolpaths, seen from above, in PrusaSlicer's preview colours, the layer below in grey; `layer` (1-based as in the slider) or `z` in mm, default the middle layer; plus extruded mm per feature. No GUI, works while PrusaSlicer is closed; pairs with the layer / Z of `gcode_risk_report` findings |
| `gcode_verify` | Does a G-code (newest export by default) really contain these settings? Expected values in GUI notation (`{"fill_density": "20%", "seam_position": "Rear"}`), converted with the file's own config and compared with its config block: matched, mismatches (expected / actual), missing, skipped. Read only |
| `inspect_print_file` | What is in a `.gcode` / `.3mf` before printing: PrusaSlicer version and export time, presets, key settings (layers, walls, infill, supports, brim, temperatures), estimates (time, filament, cost), objects, thumbnails, and whether `gcode_risk_report` ran on exactly this file version (also shown in the `printer_upload` confirmation). Read only |
| `ini_profile` / `ini_profile_list` | Write a complete PrusaSlicer config file `profiles/<name>.ini`: base = an export, a saved `.3mf` or an `.ini` (default: newest export), plus a snapshot and / or changes in GUI notation (`20%`, `on`, `Rear`, `retract_length[1]`); text fields are reported as skipped. PrusaSlicer's own CLI reads it back headless (temporary data folder). Nothing is loaded: File > Import > Import Config is your step |
| `diagnose_print` | Print defect diagnosis (stringing, warping, poor adhesion, under / over-extrusion, elephant foot, sagging bridges, curling overhangs, zits, top surface gaps, ringing, weak layers, layer shift, bulging corners, wrong dimensions; free text works): causes in order, involved settings with page, current and proposed value (active filament overrides first), manual checks, a `proposed_batch` for `set_settings`. Names the calibration test that finds the right value, if there is one. Read only; without a defect the newest `print_feedback` issue is used |
| `object_overrides` / `object_setting_set` / `object_setting_remove` | Live per-object overrides (incl. unsaved): list, change an existing one with read-back, remove one (`confirm=true`). New overrides: right-click the object in PrusaSlicer > Add settings |
| `object_settings` | Per-object / per-part / per-layer-range overrides of the project (or any .3mf), with the global value; read only |
| `gcode_risk_report` | Risk check of an exported ASCII G-code before printing: volumetric flow vs. filament limit, feedrate / acceleration vs. machine limits, warping (ASA/ABS/PC/PA, large first layer, no brim), long unsupported bridge spans (free span over the layer below; internal bridges over infill are not rated), layers faster than the cooling time; each finding with severity, layer, Z, line, evidence, advice. Read only, ~15 s per 100 MB |
| `gcode_toolpath_metrics` | Where time and material go: per feature (perimeters, infill, bridges, support, travel, retracts, start / end G-code) path length, nominal time and share, filament m / mm³ / g, moves; totals next to PrusaSlicer's own estimate. Read only |
| `gcode_postprocess` | Pause (M601), filament change (M600) or temperature change before a layer or above a height in an ASCII `.gcode`; writes `<name>_pp.gcode`, never changes the original |
| `list_pages` / `list_page_settings` | Page tree of a tab / all values on a page |
| `show_setting` | Learning mode: opens the right tab and page, scrolls to the setting and draws a red frame around it that blinks for 5 seconds. Changes nothing; clicks go through the frame. A setting hidden in Beginner / Normal mode is only reported |
| `where_is` / `rebuild_index` | Index lookup (no GUI) / full rebuild (~30 s, view restored) |
| `explain_setting` / `search_settings` / `manual_rules` | Manual: one setting, word search, rules and warning dialogs |
| `list_presets` / `select_preset` | Preset list via OCR / select with ambiguity check |
| `list_menu` / `run_menu` | Menu bar; risky commands return `needs_confirmation` until `confirm=true` |

Values are written as the GUI shows them: `100%`, `0.2`, `Gyroid`, `on` / `off`. Per-extruder settings work with or without index: `retract_length` = `retract_length[0]`.

## Command line (tests without the Claude app)

```powershell
cd C:\path\to\SliceMate-mcp
uv run slicemate_mcp.py --version
uv run slicemate_mcp.py --cli status
uv run slicemate_mcp.py --cli start [wait_s]
uv run slicemate_mcp.py --cli get fill_density
uv run slicemate_mcp.py --cli set fill_angle 45 --dry-run
uv run slicemate_mcp.py --cli presets filament
uv run slicemate_mcp.py --cli explain fill_pattern
uv run slicemate_mcp.py --cli show seam_position [seconds]   # learning mode: blinking frame around the setting
uv run slicemate_mcp.py --cli run "View/Top"
uv run slicemate_mcp.py --cli slice
uv run slicemate_mcp.py --cli batch ironing=on ironing_speed=20 --dry-run
uv run slicemate_mcp.py --cli snap before_tuning [--full]
uv run slicemate_mcp.py --cli diff before_tuning
uv run slicemate_mcp.py --cli restore before_tuning --dry-run
uv run slicemate_mcp.py --cli changes [print|filament|printer] [--system]
uv run slicemate_mcp.py --cli reset fill_angle [tab] [--dry-run]
uv run slicemate_mcp.py --cli mode [beginner|normal|expert]
uv run slicemate_mcp.py --cli recipes
uv run slicemate_mcp.py --cli recipe strong-part --dry-run
uv run slicemate_mcp.py --cli objects
uv run slicemate_mcp.py --cli transform '{"index": 0, "position": {"x": 120}}' [--confirm]
uv run slicemate_mcp.py --cli printer
uv run slicemate_mcp.py --cli compare '{"3 walls": {"perimeters": "3"}, "5 walls": {"perimeters": "5"}}'
uv run slicemate_mcp.py --cli shot preview
uv run slicemate_mcp.py --cli pfiles
uv run slicemate_mcp.py --cli preflight [file.gcode]
uv run slicemate_mcp.py --cli layer 47 | layer z=12.4 [file=x.gcode] [width=1000]
uv run slicemate_mcp.py --cli printability [part.stl|project.3mf] [nozzle=0.4] [step=0.5]
uv run slicemate_mcp.py --cli cost [file.gcode] [power_w=90] [price_kwh=0.339]
uv run slicemate_mcp.py --cli edit '{"paint": [{"kind": "seam", "region": {"facing": "back"}}]}' [source=x.3mf] [--slice]
uv run slicemate_mcp.py --cli calib max_flow temperature=225 config=part_0.6n.gcode   # or temperature | pressure_lines | pressure_advance | flow_tiles | flow_blocks | retraction | shrinkage | ironing
uv run slicemate_mcp.py --cli calib read z=31      # or tile=5
uv run slicemate_mcp.py --cli calib cycle start level=quick   # then: calib cycle build | calib result z=31 (or tile=18) | calib cycle
uv run slicemate_mcp.py --cli calib finish name="My ePLA 0.6" --confirm
uv run slicemate_mcp.py --cli calib preset "Maker PLA White" "Generic PLA @COREONE HF0.6" nozzle_min=200 nozzle_max=230 vendor=Maker --confirm   # new filament: its own preset, version 0.1.0
uv run slicemate_mcp.py --cli calib first_layer             # one-layer tiles; then: calib read tile=3
uv run slicemate_mcp.py --cli calib patuner hours=24 [--apply]  # results of a running PrusaPATuner; --apply stores them in the session
uv run slicemate_mcp.py --cli calib report                  # Markdown report of the last used calibration
uv run slicemate_mcp.py --cli calib cycle start like="My ePLA black"   # same filament, new colour: take over, test temperature and flow again
uv run slicemate_mcp.py --cli series 14 done=4 deadline=16:00 sleep_from=01:00 sleep_to=07:00 [--after]
uv run slicemate_mcp.py --cli open slices\copy.3mf [--confirm]      # open windows = list
uv run slicemate_mcp.py --cli cut part.stl axis=x parts=2 pins=2 [--plate]      # or positions=50,120
uv run slicemate_mcp.py --cli split part.stl [--plate]
uv run slicemate_mcp.py --cli spool save name="ePLA grey" profile=FormFutura_EasyFil_ePLA gross_g=640 loaded=on
uv run slicemate_mcp.py --cli spool check prints=5      # list | use prints=1
uv run slicemate_mcp.py --cli newfilament "My ePLA HF0.6" "FormFutura_EasyFil_ePLA" temperature=225 [--confirm]
uv run slicemate_mcp.py --cli model [file.3mf|file.stl] [view=iso_back] [object=0] [width=800]
uv run slicemate_mcp.py --cli ranges 2-4 layer_height=0.1 fill_density=40% [object=0] [source=x.3mf] [--slice]
uv run slicemate_mcp.py --cli verify [file.gcode] fill_density=20% seam_position=Rear
uv run slicemate_mcp.py --cli upload [file] [--start] [--confirm] [--override-preflight]
uv run slicemate_mcp.py --cli control pause|resume|stop|start|delete [file] [--confirm]
uv run slicemate_mcp.py --cli wait finished 1800
uv run slicemate_mcp.py --cli cam [max_width]
uv run slicemate_mcp.py --cli backup [--save --confirm]
uv run slicemate_mcp.py --cli check [--write]
uv run slicemate_mcp.py --cli feedback 4 good adhesion, slight stringing
uv run slicemate_mcp.py --cli mesh
uv run slicemate_mcp.py --cli orient [index] [--apply --confirm]
uv run slicemate_mcp.py --cli objsettings [file.3mf]
uv run slicemate_mcp.py --cli objlive [index]
uv run slicemate_mcp.py --cli objset 1 perimeter_speed 90 [--dry-run]
uv run slicemate_mcp.py --cli risk [file.gcode] [max_flow]
uv run slicemate_mcp.py --cli metrics [file.gcode]
uv run slicemate_mcp.py --cli diagnose stringing [--no-live]
uv run slicemate_mcp.py --cli inspect [file.gcode|file.3mf]
uv run slicemate_mcp.py --cli recommend outdoor [material=ASA] [variant="COREONE HF0.4"] [--no-live]
uv run slicemate_mcp.py --cli filaments prusament pla variant="COREONE HF0.4"
uv run slicemate_mcp.py --cli printables spool holder [order=popular] [limit=10] [free]
uv run slicemate_mcp.py --cli pmodel 3161
uv run slicemate_mcp.py --cli pdownload 3161 [file.stl ...] [--confirm]
uv run slicemate_mcp.py --cli plate a.stl:3 b.stl [export=gcode] [config=..] [fill_density=20%]
uv run slicemate_mcp.py --cli slicefile part.stl [config.gcode|.3mf|.ini|profile] fill_density=20%
uv run slicemate_mcp.py --cli ini my_profile [base.gcode|.3mf|.ini] fill_density=20% ironing=on
uv run slicemate_mcp.py --cli pp part.gcode '[{"type": "pause", "z": 8.0, "message": "Insert magnets"}]'
```

## Guided filament calibration

### New filament: the preset comes first (since 2.7.3)

For a filament that has no preset yet, the calibration starts with the preset and ends with the same one:

1. Tell Claude the maker, the type and the colour, and upload the data sheet or name its values (temperatures, density and so on).
2. `calibration_preset` shows a plan and, after your OK, creates your own filament preset: a complete copy of a generic filament of the same type for your printer and nozzle, with the data sheet values. Where the data sheet gives a range, the value of the base stays when it lies inside (it is tuned for the nozzle); otherwise the nearest limit is set.
3. "Calibrate this filament" then works on this preset. Every test is sliced with the printer and print preset selected in PrusaSlicer and this filament preset as it is saved. The temperature test covers the range of the data sheet.
4. Every result is written into the preset right away. The file from before each change is kept in `calibration\presets\versions\`.
5. `calibration_finish` checks a sliced control print and makes the preset its final version. No second preset is created.

The notes of the preset say how far it is:

| Version | State |
|---|---|
| 0.0.1 | Blank copy of the base, no data yet |
| 0.1.0 | Data sheet values are in |
| 0.1.1, 0.1.2 ... | One per calibration result |
| 1.0.0 | Every step done or left out, control print checked |
| 1.0.1 ..., then 1.1.0 | Changed after the finish, then finished again |

- **Keep PrusaSlicer closed during this calibration.** It reads presets only when it starts and would write its old values back. SliceMate does not change the preset while PrusaSlicer is open: the result stays in the calibration and is written before the next test.
- Only the preset that is calibrated is changed, and only if it is one of your own. System presets are never touched.
- The pre-print check names a filament preset whose calibration is not finished.
- A new colour of a calibrated filament: make its preset with `calibration_preset` and the calibrated preset as base. It starts at 0.1.0 again, with the values and the data sheet range taken over.
- Tested with simulated calibrations and, with the real PrusaSlicer, on a copy of a preset folder (preset, temperature test, update, control print). A complete calibration printed this way is still to come.

### Existing preset

Select your printer and print preset in PrusaSlicer, close it, then ask Claude: "Calibrate <preset name>". SliceMate works on this preset itself (since 2.8.0): every result is written into it right away, the file from before is kept in `calibration\presets\versions\`. SliceMate then leads through the tests one by one:

| Level | Tests |
|---|---|
| `quick` | Temperature, pressure advance |
| `standard` | Temperature, max flow, pressure advance, flow |
| `thorough` | Standard, finer pressure advance and flow tests, ironing |
| `complete` | Thorough, retraction, shrinkage (needs a caliper), first layer |
| `recheck` | Temperature and flow only; everything else is taken over from another filament (see below) |
| `temperature`, `max_flow`, `pressure_advance`, `flow`, `ironing`, `retraction`, `shrinkage`, `first_layer` | Only this one test, for example "Calibrate only pressure advance" |

1. SliceMate writes the test G-code. Printing it needs your OK every time.
2. You look at the print and tell Claude the height, the line number or the tile that looks best.
3. The next test is printed with the results so far. You can stop at any time and continue days later.
4. At the end you see before and after, and the existing preset becomes its final version. You get a **new** preset only when you ask for one.

For the shrinkage test, print or open the [measuring plan (PDF)](docs/Shrinkage_Test_Measuring_Plan.pdf): it shows where to put the caliper and has a table for your readings.

More around the calibration (since 2.6.5):

- **First layer test:** one layer of tiles with -10 to +10 % filament shows whether the first layer is pressed on right. The test never changes the nozzle height. The result is either "nothing to change" or a Z offset for the printer settings, which is applied only after your OK.
- **PrusaPATuner:** if [PrusaPATuner](https://github.com/CNCKitchen/PrusaPATuner) runs on the same PC, ask "Take the results from PATuner". SliceMate reads pressure advance and max flow of the newest runs and stores them in the calibration after your OK; no test print is needed for these two. It only reads there and never starts a measurement. The address is `PATUNER_URL` in the script header.
- **Flow cross-check with the load cell (experimental):** print the `flow_blocks` test through PATuner's Live Map and the nozzle force is recorded for every block. In one test print (white ePLA, 0.6 mm nozzle, 2026-12-26) the force followed the multiplier (correlation 0.99 over 0.90 to 1.10), stayed flat through the layers up to 1.01, rose slightly at 1.05 and by a third at 1.10, and agreed with the eye on every block. Use it to confirm a flow decision that was made by eye: it flags overfilling of about 5 % or more, it cannot separate 1.00 from 1.01, and too little material shows only weakly. Limits: one run on one printer; the evaluation was done by hand from PATuner's recording (SliceMate does not read Live Map recordings, and PATuner does not evaluate blocks); the sensor baseline drifts while the printer warms up and has to be taken out; and PATuner's Live Map shows a print with one object after another as one object per layer, while its raw recording is complete.
- **Same filament, new colour:** ask "Calibrate this filament like my <other preset>". The results of the finished calibration are taken over, and only temperature and flow are tested again. If the temperature turns out different, the taken-over pressure advance and max flow are marked as outdated and not used.
- **Report:** ask "Write the calibration report". You get one Markdown page with the values before and after, every test and all readings.

If the project was printed with other temperatures or limits than the saved preset, SliceMate says so before the first print; the tests and the new preset use the values of the project. The results are only valid for that filament and that nozzle. Pressure advance is written as one extra line at the end of the filament's start G-code, which works only for the calibrated nozzle; Prusa's own text stays as it is. Restart PrusaSlicer to see the new preset. The value of pressure advance needs a printer that knows `M572` (for example CORE One, MK4 and XL).

## G-code post-processing, risk report and binary G-code

Post-processing and the risk report need ASCII `.gcode`. PrusaSlicer writes binary `.bgcode` only when both switches are on: Preferences > Other > "Use binary G-code when the printer supports it" and Printer Settings > General > "Supports binary G-code". Switch either of them off to export ASCII. A bgcode converter library would make this unnecessary, but Prusa publishes no official Python package, only third-party ones, so none is included.

## PrusaLink setup (printer_status)

The password is never stored in clear text. It goes into the Windows Credential Manager, encrypted with your Windows login (DPAPI), and the MCP reads it at runtime.

1. Store the password once. `cmdkey` asks for it at a hidden prompt; nothing is shown or written to a file:

   ```powershell
   cmdkey /generic:PrusaLink /user:maker /pass
   ```

   The printer shows user and password under Settings > Network > PrusaLink. To use an API key instead: `cmdkey /generic:PrusaLink /user:apikey /pass` and enter the key.
2. Create `prusalink.json` in this folder with only the address: `{"host": "192.168.x.y"}`
3. Check: `uv run slicemate_mcp.py --cli printer`

### Printer actions: switch and one-time code (since 1.20.0)

- **Switch:** upload, start, pause, resume, stop and delete are refused until `prusalink.json` has `"printer_control": true`. Without it, not even a request goes to the printer.
- **One-time code:** the first call (without confirm) shows a 6-digit code as a Windows notification on this PC; Claude never sees it. Type the code into the chat as your OK. It is valid for 5 minutes, only for exactly that action (file version, start flag, job), once, with 3 tries.
- Before a code is issued, the Windows switches that would hide it are checked (Settings > System > Notifications, the group policy "Turn off toast notifications", the switch for Windows PowerShell, which sends the toast). If one is off, no code is issued and the answer names the switch. Do not disturb cannot be read; the toast is then in the notification centre (Win+N).
- **Preflight (since 1.33.0):** an upload with start first runs `print_preflight`. A block (printer busy, other filament or nozzle on the printer, high risk findings) stops it before any code is issued or any request goes to the printer; the answer lists the checks. `override_preflight=true` (CLI `--override-preflight`) continues anyway, the confirmation then shows the overridden blockers. An upload without start is not checked. Empty filament on the printer (`---`) is only a warning.
- `"control_code": false` turns the codes off (then `confirm=true` alone). The CLI needs the switch and `--confirm`, but no code.

Example: `{"host": "192.168.x.y", "printer_control": true}`

To change the password, run step 1 again. To remove it: `cmdkey /delete:PrusaLink`. A `password` in `prusalink.json` still works, but `printer_status` then warns that it is stored in clear text.

## Printer camera (printer_camera)

1. Switch the stream on: Prusa App > printer > camera settings > "RTSP stream on local network". The stream is `rtsp://<camera IP>/live`, port 554, no login.
2. Add it to `prusalink.json`: `"camera_rtsp": "rtsp://192.168.x.y/live"` (or only `"camera_host": "192.168.x.y"`).
3. Check: `uv run slicemate_mcp.py --cli cam`

ffmpeg runs without a shell and without a console window; only `rtsp://` sources are accepted.

## Print watcher (print_watch)

"Watch my print" starts a background program that saves a camera picture every few seconds, together with the printer's state and Z height. It works on its own while the chat is closed and ends soon after the print. It only reads the camera and the printer status.

- Needs the camera setup above and the PrusaLink setup.
- Pictures: `watch\<date_time>\frame_00001.jpg` and so on, the newest also as `live.jpg`, the list in `frames.jsonl`. Nothing is deleted automatically; up to 1000 MB per print.
- Command line: `uv run slicemate_mcp.py --cli watch start 5`, `--cli watch`, `--cli watch stop`

### Spaghetti detection (experimental)

While a print is watched, SliceMate looks for spaghetti in the camera pictures. When 3 of the last 5 pictures look like a failure, a Windows notification appears (and one on the phone, if set up), and the marked picture is saved as `alarm_01.jpg` in the run's folder. It never pauses or stops the printer. The pictures are judged on your PC; none are sent anywhere, except the alarm picture when phone alarms are set up.

**Set it up once.** The model comes from [Obico](https://github.com/TheSpaghettiDetective/obico-server) (formerly The Spaghetti Detective), AGPL-3.0. It is not part of SliceMate. In a Command Prompt, for the bundle:

```bat
mkdir "%USERPROFILE%\SliceMate\models\obico"
curl.exe -L -o "%USERPROFILE%\SliceMate\models\obico\model.onnx" https://github.com/TheSpaghettiDetective/obico-server/releases/download/ml-models-2026-11-23/model-weights-5a6b1be1fa.onnx
certutil -hashfile "%USERPROFILE%\SliceMate\models\obico\model.onnx" SHA256
```

The file has 202 MB, and the last command must show `0a6ebd8e30dbf6a450c50f9c0a5406f04ba7eb1c99fd5996e888c78bb383b9aa`. With the manual setup, put it into `models\obico` next to the script instead. Without the model everything else of the print watcher works.

- **What it finds:** real tangles from about 2 cm, if the camera sees them. It does not see layer shifts, a poor first layer or a clogged nozzle. No alarm is no proof of a good print.
- **False alarms:** fine lettering and small grids can look like spaghetti. Where the print file is found on the PC, SliceMate knows these places and leaves them out; it can still happen. Tell it with "False alarm" (see [Your verdict on alarms](#your-verdict-on-alarms)).
- **How far it is tested:** pictures of real ASA tangles in four situations and a handful of watched prints, with one printer, one camera and two camera positions.
- **Camera:** set it to FHD (1920 x 1080). With a smaller picture only large tangles are found. `[inspect] area` limits the check to the bed.
- **Graphics card:** used through DirectML (`[gpu] card` in slicemate.ini), otherwise the processor. About 0.3 s per picture on a Radeon Pro 570X.

### Other alarms

- **Fans, temperatures, printer state:** hotend fan too slow, nozzle or bed away from the target, chamber temperature drops, pause, printer needs help or does not answer. `[values] use = off` ends them.
- **Warping (experimental):** a message when a corner has lifted by about 0.4 mm and again at 1 mm, in the first 10 mm of height. It needs a straight edge of at least 3 cm turned to the camera, a filament in another colour than the bed, and `camera_model.json`, the measured position of your camera. **SliceMate has no tool to measure the camera yet, so for now this alarm stays off on other PCs.** Developed on one warped and one good print. With a brim it follows the edge of the brim and does not notice a part that tears off it.
- **Part gone or moved (silent test):** only written down, no message, because it is not reliable yet. It also needs `camera_model.json`.
- **Something on the bed (needs `[inspect] area`):** the warm-up pictures are compared with older pictures of the empty bed.

### Phone alarm (ntfy)

Alarms can also go to your phone, with the marked picture. Install the app **ntfy** (Android, iOS), subscribe to a topic with a long random name, and put the same name into `slicemate.ini` under `[phone]`. Test: `uv run slicemate_mcp.py --cli watch phone_test`

- The topic works like a password: anyone who knows it can read the messages. Never publish `slicemate.ini`.
- Message and picture go through the server in `[phone] server` (default: the public ntfy.sh, which keeps pictures for a few hours). `picture = off` sends text only. You can also run your own ntfy server.

### Live page

`print_watch start` opens the live page in the browser (`[page] open = off`: only gives the address) at an address such as `http://127.0.0.1:8767/`: newest picture (also full screen), live video, the print in 3D from its real lines, growing with the part (a simple vase when the print file is not found on this PC), finish time, temperatures of nozzle, bed and chamber with their curves, fans, speed, flow, height, spaghetti score, alarms and, after the print, the time-lapse. Values the printer does not report are left out. A camera picture is shown only while it is new (at most 30 seconds or three intervals old). It opens only on this PC and ends by itself 30 minutes after nobody uses it any more. Use it instead of the camera view in the Prusa app: a second viewer disturbs the camera stream.

**Chamber temperature and filtration fan** are not reported by PrusaLink. The printer can send them itself: on the printer open Settings > Network > Metrics & Log, enter the address of this PC and a port, and switch on `chamber_temp` and `xbe_fan` in the Metrics List. With `pos_x`, `pos_y` and `pos_z` the nozzle on the live page follows the real one, about 0.4 s late. Without them it follows the printer's place in the print file (sent by default, usually right to within a second; text G-code only). The printer forgets switched-on metrics when it restarts. Switched on 36 to 72 minutes after its start, they can stay silent for up to 36 minutes (firmware 9.2.0). Put the same port into `slicemate.ini` under `[metrics]`. SliceMate only listens, and only while a print runs. PrusaPATuner uses the same way: use the same port, SliceMate stays away during its tests.

### Time-lapse

After the print the pictures become `timelapse.mp4` in the run's folder (without the warm-up, at most 40 seconds plus a still picture at the end), encoded on the graphics card if it can, otherwise on the processor. Again for the newest run: `--cli watch timelapse`

### Your verdict on alarms

"Real failure" and "False alarm" on the live page (or in the chat), and "missed" for a failure without an alarm. The verdicts and pictures are kept in `watch\feedback`. From them SliceMate says whether another `[inspect] limit` would fit better; it never changes the limit itself.

### slicemate.ini (optional)

Settings that differ from PC to PC. Create the file next to the script (or in the data folder); without it the defaults below apply.

```ini
[gpu]
; primary = the card that drives the main screen, part of a card's name (e.g. 570X), or off
; used by the spaghetti detection
card = primary

[watch]
; seconds between two pictures
interval = 10
; video after every print: on or off
timelapse = on

[inspect]
; spaghetti detection: on or off; limit = score (0 to 1) that counts as a failure, higher = fewer alarms
use = on
limit = 0.25
; corners of the part of the picture that counts, "x,y x,y x,y ..." in percent from the top left, empty = everything
; belongs to one camera position
area =

[values]
; alarms for fans, temperatures and printer state: on or off
use = on

[warp]
; warping alarm: on, silent (only written down) or off; needs camera_model.json
use = on

[expect]
; is the part still in its place: silent (only written down), on or off; needs camera_model.json
use = silent

[phone]
; ntfy topic, empty = no phone messages; keep it secret
topic =
server = https://ntfy.sh
picture = on

[page]
; port of the live page on this PC, or off
port = 8767
; open the page in the browser when a watch starts: on or off
open = on
; live video on the page: on or off
video = on
; age of the camera picture in seconds; the 3D model waits that long
delay = 0.7
; get the print file from the printer when it is not on this PC: off, warmup (stops when the print begins) or always
fetch = off
; view_turn, view_tilt, view_lean, view_distance, view_size: set with the sliders under "Angle" on the page

[metrics]
; port to which the printer sends its metrics (chamber temperature, filtration fan, position), or off
port = off

[tools]
; full, or small: about 30 tools with short descriptions, for small local models
set = full

[tips]
; message when a print preset for strong parts is selected: on or off; word = the word in its name
use = on
word = STRONG
```

**Tips for strong parts (since 2.8.5):** nozzle temperature and fan belong to the filament preset, so a "strong" print preset cannot set them. When a print preset with the word STRONG is selected, SliceMate shows one Windows notification with the filament settings that would add strength (PLA: hotter nozzle up to 250 °C and the manufacturer's limit from the preset notes, less fan; PETG, PCTG and flexible filament: hotter within the maker's range, less fan for PETG and PCTG; ABS, ASA, PC, HIPS: less fan, warm chamber; nothing for carbon or glass filled filament). `prusaslicer_status` and `select_preset` give the same tip as `strength_tip`. Nothing is changed.

`uv run slicemate_mcp.py --cli gpu` shows the graphics cards and the one that is chosen.

## Settings in the script

All values you may want to change are in the block **USER SETTINGS (edit here)** at the top of `slicemate_mcp.py`; every other constant follows right below it (version / files and folders, fixed values and tables, runtime state). Use a decimal point in the script.

| Variable | Initial value | Meaning |
|---|---|---|
| `PRICE_KWH` | 0.339 | electricity price per kWh incl. VAT (EUR), default for `print_cost` and `compare_variants` |
| `POWER_W` | PLA 90, PETG 100, PCTG 100, FLEX 90, ABS 110, ASA 110, HIPS 110, PC 120, PA 120, PP 100 | average printer power while printing (W) per filament type; PLA / ABS are Prusa's CORE One figures, the rest MCP estimates (replace with your own measurements) |
| `POWER_W_OTHER` | 100 | power for filament types not in `POWER_W` |
| `FLOW_FALLBACK` | per material | max volumetric flow when a profile sets none (risk report) |
| `CODE_TTL_S`, `CODE_MAX_TRIES` | 300, 3 | one-time code lifetime and wrong attempts |
| `UPLOAD_RATE_KBS`, `UPLOAD_BACKGROUND_KB` | 15, 1024 | upload timeout rate, size limit for background uploads |
| `CAMERA_PORT`, `CAMERA_TIMEOUT_S` | 554, 15 | printer camera |
| `PRUSASLICER_EXE` | 3 paths | where `prusaslicer_start` looks for PrusaSlicer |
| `SLICE_INFO_WAIT_S`, `CACHE_MAX_ENTRIES`, `PRINTABLES_MAX_MB` | 120, 40, 500 | slicing wait, preset cache size, download limit |
| `PRINT_RES`, `THIN_MAX_ROWS` | 0.05, 4000 | printability check resolution |

**Regional settings:** numbers you give to the tools or the CLI may use a decimal comma or point (`0,2` = `0.2`, `33,9 ct`, `1.234,5`). A setting written into PrusaSlicer is always sent with a point (PrusaSlicer would ask about a comma in a dialog); lists such as `0.4,0.4` (two extruders) are never changed.

## Tests

Open a saved project in PrusaSlicer, then run:

```powershell
$w='--with'; $a=@($w,'mcp<2',$w,'winrt-runtime',$w,'winrt-Windows.Foundation',$w,'winrt-Windows.Foundation.Collections',
  $w,'winrt-Windows.Media.Ocr',$w,'winrt-Windows.Graphics.Imaging',$w,'winrt-Windows.Storage.Streams',$w,'winrt-Windows.Globalization',$w,'pillow',$w,'numpy')
uv run -q @a python test_live.py            # all tests (about 5 min)
uv run -q @a python test_live.py --offline  # only the tests without PrusaSlicer
uv run -q @a python test_live.py --only reset,basics   # only these test groups (names as in run(...))
```

Groups that need no PrusaSlicer window (`printables live`, `filament db live`, `inspect live`) also run with `--only` while PrusaSlicer is closed, so it never has to be started just for them.

Long runs from another program (for example detached via `Invoke-CimMethod Win32_Process Create`) need the `--with` list above and an empty `VIRTUAL_ENV` (`set VIRTUAL_ENV= && uv run -q ... python -u test_live.py`): otherwise uv may use a foreign virtual environment without `mcp` / winrt (found 2026-11-28).

Object changes (move / scale / size) leave PrusaSlicer's unsaved marker even when undone, so the `transform` live test writes only with `--allow-dirty` or on a project that already has unsaved changes; otherwise it skips with that reason. All values are restored either way.

Every live change is restored. At the end, the unsaved-changes flag must be unchanged and no dialog may be open.

## How it finds and changes settings (short)

1. **Field to key:** every PrusaSlicer field tooltip ends with `parameter name : <key>`. The tooltips are read from PrusaSlicer's memory (`TTM_ENUMTOOLS` / `TTM_GETTEXT`).
2. **Where:** `settings_index.json` says which tab and page. The tab is selected with a posted click on the top bar, and the page with `TVM_SELECTITEM`.
3. **Write:** the method depends on the field type.
   - Text fields: `WM_SETTEXT` + Enter.
   - Checkboxes: `BM_CLICK`. Their state is read from an image of the control, because they are owner-drawn.
   - Choice lists: open the list, find the entry with OCR, click it once.
4. **Safety:** before and after each input, open dialogs are checked. A dialog stops everything and is reported.

## Rebuilding the manual (new PrusaSlicer version)

```powershell
# 1. sources of the new version (no full clone needed)
git clone --filter=blob:none --no-checkout https://github.com/prusa3d/PrusaSlicer.git ps
cd ps
git show version_X.Y.Z:src/libslic3r/PrintConfig.cpp > ..\manual_builder\PrintConfig.cpp
git show version_X.Y.Z:src/slic3r/GUI/ConfigManipulation.cpp > ..\manual_builder\ConfigManipulation.cpp
git show version_X.Y.Z:src/slic3r/GUI/Tab.cpp > ..\manual_builder\Tab.cpp
cd ..\manual_builder
# 2. update rules.py by hand from ConfigManipulation.cpp / Tab.cpp (diff against the old version)
# 3. fresh GUI locations from the installed PrusaSlicer
uv run ..\slicemate_mcp.py --cli index
# 4. build
python parse_printconfig.py PrintConfig.cpp defs.json
python build_manual.py --defs defs.json --index ..\settings_index.json --out ..\prusaslicer_manual.json --version X.Y.Z
```

Then set `MANUAL_VERSION` in `slicemate_mcp.py` and run the tests. `build_manual.py` lists:

- note keys that don't exist (typos in `notes.py`);
- GUI keys without a manual entry. `Normal_legend`, `Stealth_legend` and `extruders_count` are known GUI-only keys and can be ignored.

| Builder file | Content |
|---|---|
| `parse_printconfig.py` | PrintConfig.cpp -> `defs.json` (559 options in 2.9.7) |
| `rules.py` | Enable conditions (`R`), warning dialogs (`WARNINGS`), general rules |
| `notes.py` | Practical notes per setting (Claude's guidance, not official) |
| `build_manual.py` | Merges everything, adds filament overrides, machine limits and `gui_access` |

## Building the bundle

The bundle needs only these files, copied into an empty folder: `mcpb/manifest.json`, `mcpb/pyproject.toml`, `slicemate_mcp.py`, `prusaslicer_manual.json`, `settings_index.json`, `README.md`, `LICENSE`, `recipes/strong-part.json` and `docs/Shrinkage_Test_Measuring_Plan.pdf` (the last two in their folders). Then:

```powershell
npx @anthropic-ai/mcpb validate <folder>\manifest.json
npx @anthropic-ai/mcpb pack <folder> SliceMate-mcp.mcpb
```

The version is in `slicemate_mcp.py`, `mcpb/manifest.json` and `mcpb/pyproject.toml`; keep them equal. The dependencies are in the script header and in `mcpb/pyproject.toml`.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `prusaslicer_running: false` | PrusaSlicer not open; start it and open a project |
| `dialog_open: true` | PrusaSlicer shows a dialog; answer it in PrusaSlicer, then try again |
| `field is greyed out` | Another setting disables it; see `enabled_when` in the result |
| `not found in the GUI` | Expert mode off, or hidden by another setting; switch to Expert mode |
| Preset not found / ambiguous | Use the full name from `list_presets`; OCR may misspell (CF10 -> CFIO) |
| Server does not start in Claude | Check the log file; run `uv run slicemate_mcp.py --version` in a terminal |
| `printer_camera`: camera not reachable | Camera offline or RTSP switched off in the Prusa App; check `camera_rtsp` |
| `printer_camera`: ffmpeg not found | Install ffmpeg (`winget install Gyan.FFmpeg`), then restart the Claude app |
| `PrusaSlicer's interface is not set to English` | In PrusaSlicer: Configuration > Language > English, then restart PrusaSlicer |
| Wrong settings after a PrusaSlicer update | Delete `settings_index.json` or call `rebuild_index`; run the tests |
| Spaghetti detector does not run | `models\obico\model.onnx` missing or in the wrong folder, or the packages could not be downloaded; see `inspect.log` in the run's folder |
| Live page shows a vase, not the model | The print file is not on this PC under the same name and size |

## Contributing and security

Issues and pull requests are welcome. Please run the offline tests before a pull request. Never post `prusalink.json`, `slicemate.ini` (it contains your ntfy topic), passwords, one-time codes or your printer's address in an issue.

## Acknowledgements

A big thank you to everyone behind the projects below for the effort they put in. SliceMate stands on their shoulders. **THANK YOU!**

- [PrusaMCP](https://github.com/Noosbai/PrusaMCP) (Noosbai): defect diagnosis, `.ini` profiles, filament search, printability check, print cost
- [OpenGalatea](https://github.com/GLechevalier/OpenGalatea) (GLechevalier): Printables search, check before printing
- [PrusaSlicer-MCP](https://glama.ai/mcp/servers/JorgeAlbareda/PrusaSlicer-MCP) (JorgeAlbareda): verified slicing, layer preview, height ranges, plate builder
- [mcp-3D-printer-server](https://github.com/DMontgomery40/mcp-3D-printer-server) (DMontgomery40): print file inspection, check before printing, model pictures
- [PrusaSlicerMCP](https://github.com/Printerials/PrusaSlicerMCP) (Printerials): cutting and splitting, spool tracking, filament presets
- [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) (Prusa Research and contributors): the slicer itself, and the built-in MCP server of the 3.0 beta, which inspired painting and project editing
- printables-cli-api (GhostTypes): helped with the Printables queries
- [OrcaSlicer](https://www.orcaslicer.com/) (OrcaSlicer team and contributors): its built-in calibration tests were the model for SliceMate's tests for temperature, max flow, pressure advance, flow and retraction
- [orca-filament-calibrator](https://github.com/tecnologer/orca-filament-calibrator) (tecnologer): the idea of a guided calibration per filament that computes the values from your readings and writes them into a filament preset
- [PrusaPATuner](https://github.com/CNCKitchen/PrusaPATuner) (CNC Kitchen, Stefan Hermann): measures pressure advance and max volumetric flow with the load cell of the printer. It is a separate tool and not part of SliceMate; since 2.6.5 SliceMate can read its results (`patuner_results`). In combination with [Windows-MCP](#recommended-companion-windows-mcp-optional), it will significantly simplify the pressure advance and max volumetric flow calibration
- [Simple extrusion test part](https://www.printables.com/model/81209-simple-extrusion-test-part) (CNC Kitchen, Stefan Hermann): the idea behind the flow blocks, a flow test part that does not stand on its first layer. SliceMate builds its own geometry and layout
- [SliceMate for Bambu Studio](https://github.com/ssssonnyyyy/SliceMate) (ssssonnyyyy): an unrelated project with the same name. It gave the ideas for the feedback insights, the stand check, the plate fill and the strength by load; SliceMate-mcp implements them in its own way

The features listed are the ideas these projects inspired.

**The print watcher** builds on the work of others, too:

- [Obico](https://github.com/TheSpaghettiDetective/obico-server) (formerly The Spaghetti Detective; AGPL-3.0): the failure detection model that makes the spaghetti detection possible. You download it from Obico; SliceMate brings its own code around it
- [Mainsail](https://github.com/mainsail-crew/mainsail) (Mainsail Crew): the idea of a dashboard with cards for the live page
- [PrusaPATuner](https://github.com/CNCKitchen/PrusaPATuner) (CNC Kitchen, Stefan Hermann): the look of the first live page, and the way to receive the printer's own metrics
- [Prusa-Firmware-Buddy](https://github.com/prusa3d/Prusa-Firmware-Buddy) (Prusa Research): the published firmware source, which shows what the printer reports
- [libbgcode](https://github.com/prusa3d/libbgcode) (Prusa Research), [heatshrink](https://github.com/atomicobject/heatshrink) (Atomic Object) and [MeatPack](https://github.com/scottmudge/OctoPrint-MeatPack) (Scott Mudge): the formats inside binary G-code; SliceMate reads them with its own decoder

**Software it uses:** [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) (MIT), [PyWinRT](https://github.com/pywinrt/pywinrt) (MIT), [uv](https://docs.astral.sh/uv/) (MIT or Apache-2.0), [ONNX Runtime](https://github.com/microsoft/onnxruntime) with DirectML (MIT), [Pillow](https://pillow.readthedocs.io) (MIT-CMU), [NumPy](https://numpy.org) (BSD-3-Clause), [FFmpeg](https://ffmpeg.org/) (LGPL / GPL) and [ntfy](https://github.com/binwiederhier/ntfy). None of them is included in this repository.

**AI contributor:** [Claude](https://github.com/claude) (Anthropic), models "Opus" and "Fable"

## License

[GNU AGPL v3](LICENSE) or later. Copyright (C) 2026 gitCyrano5623.

`prusaslicer_manual.json`, `manual_builder/defs.json` and the rules in `manual_builder/rules.py` are derived from the [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) sources (AGPL v3, Copyright Prusa Research and contributors).

Obico's failure detection model is not included. It has its own license (AGPL-3.0) and its own authors.

Changes per version: [CHANGELOG.md](CHANGELOG.md).
