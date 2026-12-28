"""
SYNOPSIS
    test_live.py v2.8.12 - test suite for slicemate_mcp.py

WHAT IT TESTS
    Part 1, offline (no PrusaSlicer needed): name matching for OCR text (norm, similar), value
        comparison (same), checkbox words, manual lookup, typo suggestions, search, key variants,
        ambiguity rule, menu text cleanup, manual completeness.
    Part 2, live (PrusaSlicer open with a project): reading on all three tabs, change-and-restore
        round trips for every field kind (text, editable dropdown, checkbox, choice list),
        refusal of greyed-out fields, typo errors, dry runs, preset list + dry-run selection,
        menu safety (risky command needs confirmation, safe one runs), index lookup,
        slicing + slice results, dependency-ordered batches (on and off direction), dialog
        pre-check (nothing written), snapshot save / diff / restore (test snapshot removed),
        preset changes (a changed value is detected, then restored), GUI mode round trip with an
        Expert-only setting, recipe save + dry run (test recipe removed), plater objects,
        printer status (configured or a clean 'not configured' answer), screenshot (3D view PNG),
        variant comparison (one variant, originals restored), project backup (into a temp folder),
        self-check (read only), print feedback (into a temp file).
    Part 1 also covers G-code post-processing (synthetic file) and PrusaLink upload / control
    against a simulated printer on localhost (no real printer is contacted), and the camera
    snapshot: URL rules, masking, a refused port on localhost, ffmpeg with a synthetic test frame.
    Part 2 also takes one real camera frame (read only; SKIP when the camera is unreachable).
    G-code risk report: offline on synthetic files (every rule fires once, a clean file gives no
    finding, M82 = M83, arcs, .bgcode refused); live on the newest ASCII export (read only, SKIP
    when there is none). Since 1.18.0 bridges are rated by the free span over the layer below
    (internal bridge over sparse infill = not rated, sequential objects start on the bed).
    Reset to preset: icon-zone geometry offline; live, a changed value is put back with the back
    arrow (edit field + choice list), the unsaved-changes flag returns to its start state.
    Object transform: plan validation offline; live, move / scale / size of object 0, each undone
    with Edit > Undo (all values back to the start). PrusaSlicer keeps its unsaved marker after
    any object change, even when undone, so these writes run only with --allow-dirty or when the
    project already has unsaved changes; otherwise they SKIP with that reason.
    Printer control gate: offline against the simulated printer (switch off, one-time codes: wrong,
    reused, expired, other action, changed file, too many tries, CLI trusted); live read only (the
    real config's switch, the notification switches, one notification "test, no action"). Since
    1.17.0: every Windows switch that hides toasts (mocked registry) stops the gate before a code exists.
    Toolpath metrics: offline on a synthetic file (known length / time / volume per feature, totals,
    PrusaSlicer's estimate lines); live on the newest export (filament weight vs. PrusaSlicer's).
    Fast snapshots: page planning offline; live, full vs. cached capture identical, a changed value
    is seen by the cached capture (value restored).
    Uploads: size-based timeout, background upload of a big file, and a failed request whose file
    is on the printer anyway (simulated printer).
    Start PrusaSlicer: the program is found offline; live, a running PrusaSlicer is only reported
    (no second instance is started).
    Defect diagnosis (1.19.0): table keys vs. manual, matching, proposals, batch rules, feedback
    use offline; live, the involved values are read (read only, page restored).
    .ini profiles (1.20.0): conversion and base preservation offline; live, a file from the newest
    export is read back by PrusaSlicer's CLI (headless, temporary data folder), a broken one rejected.
    Print file inspection (1.21.0): synthetic export / project / .bgcode offline, risk check bound to
    the file version; live, the newest export is inspected (read only).
    Filament database (1.22.0): synthetic bundle offline (inheritance, variants, grouping, filters);
    live, the real bundles are searched (read only).
    CLI slicing (1.23.0): command line, forced ini values, refusals offline; live, a 20 mm cube is
    sliced headless (planted post-process script must not run), output in a temp folder.
    Plate builder (1.24.0): STL reading, bed packing, 3MF round trip offline; live, 2 + 1 cubes are
    packed, sliced headless with --dont-arrange, positions and the change checked in the G-code.
    Object list (1.25.0): levels / kinds incl. layer ranges and both selection looks offline; live,
    layer rows are not objects and a selected row is still read.
    Printables (1.26.0): simulated API + file host offline (mapping, filters, plan, download, no
    overwrite, paid / foreign host refused, errors); live, a search, Benchy details and its STL
    downloaded into a temp folder that is removed (SKIP when Printables is unreachable).
    Preflight (1.27.0): simulated printer states / filament / nozzle and risk results offline; live,
    the checks on the newest export against the real printer (read only, nothing is uploaded).
    Restore after compare_variants, calibration, series planner, project_open (2.3.0): offline with a
    simulated late checkbox and a fixed clock; live, all calibration tests sliced and measured.
    Cut / split, spools, filament presets (2.2.0): geometry, bookings and preset files offline (temp
    folders); live, cut parts checked and sliced, presets accepted by PrusaSlicer's CLI.
    Project edit / model image (2.1.0): paint codec, regions, settings, picture offline; live, copies
    sliced headless by PrusaSlicer itself: painted seam, painted supports, per-object walls.
        At the end: the project's unsaved-changes flag must be as before and no dialog open.

SAFETY
    Every live change is restored right away (PrusaSlicer then clears its unsaved-changes flag).
    No preset is switched, no menu command with side effects is run, no dialog is answered.
    Start from a saved project to make the final 'modified' check meaningful.

USAGE (in the MCP folder; same packages as the server)
    --only <group,group>   run only these test groups (names as in run(...), e.g. reset, camera,
                           "gcode risk synthetic"); the live start / end safety checks always run.
                           Rule since 2026-11-28: feature tests per change, the full suite after
                           every 3rd feature.
    --allow-dirty          also run the object-changing tests (transform) on an unmodified project;
                           values are restored, but PrusaSlicer then shows the project as unsaved.
    uv run -q --with "mcp<2" --with winrt-runtime --with winrt-Windows.Foundation
        --with winrt-Windows.Foundation.Collections --with winrt-Windows.Media.Ocr
        --with winrt-Windows.Graphics.Imaging --with winrt-Windows.Storage.Streams
        --with winrt-Windows.Globalization python test_live.py [--offline]
    Output: one PASS/FAIL line per check, then "RESULT: n/m passed" and the failures.

ADAPTING
    The live tests use settings of a typical FFF print profile (fill_angle, fill_density,
    top_fill_pattern, ironing ...). If a profile hides one, change the key in live().
"""
import sys
import time
import traceback

import slicemate_mcp as m

RESULTS = []  # (name, passed, info) of every check, summarised at the end
# --only a,b: test groups to run (None = all); see run().
ONLY = None
# --allow-dirty: object tests may leave PrusaSlicer's unsaved marker (values are restored).
ALLOW_DIRTY = "--allow-dirty" in sys.argv
DIRTIED = []  # names of tests that set the unsaved marker on purpose (only with ALLOW_DIRTY)
if "--only" in sys.argv and sys.argv.index("--only") + 1 < len(sys.argv):
    ONLY = {n.strip() for n in sys.argv[sys.argv.index("--only") + 1].split(",")}


def check(name, cond, info=""):
    """Record and print one result; info (shortened) is shown only for failures."""
    RESULTS.append((name, bool(cond), str(info)[:160]))
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {('- ' + str(info)[:160]) if info and not cond else ''}")


def run(name, fn):
    """Run one test function; an unexpected exception counts as a failure instead of aborting.
    With --only, groups not listed are skipped."""
    if ONLY is not None and name not in ONLY:
        return
    try:
        fn()
    except Exception as e:
        check(name, False, f"{type(e).__name__}: {e}")
        traceback.print_exc()


# ------------------------------------------------------------------ offline
def offline():
    """Pure functions and the manual file: fast, deterministic, no GUI."""
    import tempfile
    # The presets selected in the user's PrusaSlicer must not influence a test (default_config reads them).
    m.CONFIG_FROM_PRESETS = False
    # The user's real spools must not influence a test (preflight reads them).
    m.SPOOL_FILE = m.Path(tempfile.mkdtemp()) / "spools.json"
    run("basics", offline_basics)
    run("gcode postprocess", offline_postprocess)
    run("prusalink simulated", offline_prusalink)
    run("print monitoring simulated", offline_wait)
    def tips_offline():
        """Tips for a strong print preset (2.8.5): rules per material, message once per selection, nothing changed."""
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            base = m.Path(td)
            for d in ("print", "filament", "vendor"):
                (base / d).mkdir()
            (base / "print" / "0.20mm STRONG @X.ini").write_text("perimeters = 5\n", encoding="utf-8")
            (base / "vendor" / "V.ini").write_text("[print:*common*]\na = 1\n[print:0.20mm SPEED]\na = 1\n[filament:Sys PLA]\nfilament_type = PLA\n"
                                                   "temperature = 215\nmin_fan_speed = 100\n", encoding="utf-8")

            def fil(name, kind, temp, fan, notes):
                (base / "filament" / f"{name}.ini").write_text(f"filament_type = {kind}\ntemperature = {temp}\nmin_fan_speed = {fan}\n"
                                                               f"filament_notes = \"{notes}\"\n", encoding="utf-8")
            fil("My_PLA", "PLA", 235, 80, "KEY\\n- Print temp: 200-275°C\\n- Fan speed: 80-100%")
            fil("Low_PLA", "PLA", 205, 85, "- Print temp: 185-210°C")
            fil("Easy_Wood", "PLA", 195, 85, "- Print temp: 190-240°C")
            fil("My_ASA", "ASA", 265, 15, "- Print temp: 220-270 deg C\\n- Fan speed: 0-30%")
            fil("My_PETG", "PETG", 240, 30, "- Print temp: 235-255 deg C")
            fil("Done_PLA", "PLA", 250, 30, "- Print temp: 200-275°C")
            strong = "0.20mm STRONG @X"

            def ch(name, **kw):
                return {c["key"]: c["suggested"] for c in m.strength_tip(strong, name, base, **kw)["changes"]}
            check("tips: PLA nozzle and fan", ch("My_PLA") == {"temperature": 250, "min_fan_speed": 30}, ch("My_PLA"))
            check("tips: manufacturer limit wins", ch("Low_PLA") == {"temperature": 210, "min_fan_speed": 30}, ch("Low_PLA"))
            check("tips: ASA only fan", ch("My_ASA") == {"min_fan_speed": 0}, ch("My_ASA"))
            check("tips: wood and finished PLA unchanged", ch("Easy_Wood") == ch("Done_PLA") == {})
            sysm = m.strength_tip(strong, "Sys PLA", base)
            check("tips: no range in the notes = no nozzle value", [c["key"] for c in sysm["changes"]] == ["min_fan_speed"] and
                  "no manufacturer range" in sysm["hints"][0], sysm)
            check("tips: only for a strong preset", m.strength_tip("0.20mm SPEED", "My_PLA", base) is None and
                  m.strength_tip("0.20mm HEADSTRONGER", "My_PLA", base) is None and m.strength_tip(None, "My_PLA", base) is None)
            t = m.strength_tip(strong, "My_PLA", base, changed=["filament"])
            check("tips: message fits a notification", len(t["message"]) <= 240 and "235 → 250 °C" in t["message"] and "unsaved" in t["note"], t)
            check("tips: names", "0.20mm SPEED" in m.preset_names("print", base) and strong in m.preset_names("print", base) and
                  "*common*" not in m.preset_names("print", base) and "Sys PLA" in m.preset_names("filament", base))
            m.TIPS_NAMES.clear()
        sent, st = [], {}
        step = lambda s: m.tips_step(st, s, lambda x: {"message": x[2]} if x[1] == "S" else None, lambda a, b: sent.append(b) or True)
        for s in (None, (1, "S", "a"), (1, "S", "b"), (1, "S", "b"), (1, "S", "b"), (1, "N", "b"), (1, "N", "b"), (1, "S", "b"), (1, "S", "b"), (2, "S", "b"), (2, "S", "b")):
            step(s)
        check("tips: once per selection, not while scrolling", sent == ["b", "b"], sent)
        check("tips: defaults", m.USER_INI["tips"] == {"use": "on", "word": "STRONG"})
    run("tips", tips_offline)
    run("mesh synthetic", offline_mesh)
    run("camera offline", offline_camera)
    run("gcode risk synthetic", offline_risk)
    run("manual", offline_manual)
    run("learning mode", offline_show)
    run("transform plan", offline_transform)
    run("toolpath metrics synthetic", offline_metrics)
    run("snapshot cache plan", offline_snapcache)
    run("start offline", offline_start)
    run("no autostart", offline_no_autostart)
    run("start offline", offline_jobinfo)
    run("diagnose offline", offline_diagnose)
    run("ini profile offline", offline_ini)
    run("inspect offline", offline_inspect)
    run("filament db offline", offline_filaments)
    run("recommend offline", offline_recommend)
    run("slice file offline", offline_slicefile)
    run("verify offline", offline_verify)
    run("layer image offline", offline_layer_image)
    run("printability offline", offline_printability)
    run("ranges offline", offline_ranges)
    run("project edit offline", offline_project_edit)
    run("model image offline", offline_model_image)
    run("cut offline", offline_cut)
    run("spools offline", offline_spools)
    run("filament preset offline", offline_filament_preset)
    run("restore offline", offline_restore)
    run("calibration offline", offline_calibration)
    run("pressure lines offline", offline_pressure_lines)
    run("flow tiles offline", offline_flow_tiles)
    run("retraction and shrinkage offline", offline_retraction_shrinkage)
    run("calibration session offline", offline_calib_session)
    run("calibration finish offline", offline_calib_finish)
    run("calibration extras offline", offline_calib_extras)
    run("v2.7.1 offline", offline_v271)
    run("v2.7.2 offline", offline_v272)
    run("v2.7.3 offline", offline_v273)
    run("v2.7.3 offline, session", offline_v273_session)
    run("v2.7.3 offline, preset update", offline_v273_update)
    run("v2.7.4 offline", offline_v274)
    run("v2.7.5 offline", offline_v275)
    run("v2.7.6 offline", offline_v276)
    run("v2.7.7 offline", offline_v277)
    run("v2.7.8 offline", offline_v278)
    run("v2.7.9 offline", offline_v279)
    run("v2.7.10 offline", offline_v2710)
    run("v2.7.11 offline", offline_v2711)
    run("v2.7.12 offline", offline_v2712)
    run("v2.7.13 offline", offline_v2713)
    run("v2.7.14 offline", offline_v2714)
    run("v2.7.15 offline", offline_v2715)
    run("v2.7.16 offline", offline_v2716)
    run("v2.7.17 offline", offline_v2717)
    run("v2.7.18 offline", offline_v2718)
    run("v2.7.19 offline", offline_v2719)
    run("v2.7.20 offline", offline_v2720)
    run("v2.7.21 offline", offline_v2721)
    run("v2.7.24 offline", offline_v2724)
    run("v2.8.1 offline", offline_v281)
    run("v2.8.2 offline", offline_v282)
    run("v2.8.3 offline", offline_v283)
    run("v2.8.6 offline", offline_v286)
    run("v2.8.7 offline", offline_v287)
    run("v2.8.8 offline", offline_v288)
    run("v2.8.9 offline", offline_v289)
    run("v2.8.11 offline", offline_v2811)
    run("series offline", offline_series)
    run("project open offline", offline_project_open)
    run("cost offline", offline_cost)
    run("data folder offline", offline_data_dir)
    run("cleanup offline", offline_cleanup)
    run("plate offline", offline_plate)
    run("object rows offline", offline_object_rows)
    run("printables offline", offline_printables)


def offline_basics():
    """Name matching, value comparison, manual lookups, menu text, durations, icon geometry."""
    check("norm folds OCR confusions", m.norm("Kratos_0.4 (modified)") == m.norm("kratos o.4"))
    check("similar exact = 1", m.similar("Extrudr DuraPro ASA", "Extrudr DuraPro ASA") == 1.0)
    check("similar partial capped", m.similar("Extrudr DuraPro ASA @CORE One", "DuraPro ASA") <= 0.97)
    check("similar empty = 0", m.similar("", "x") == 0.0)
    check("same 100% == 100", m.Slicer.same("100%", "100"))
    check("same 0.2 == 0.20", m.Slicer.same("0.2", "0.20"))
    check("same 0.2 != 0.3", not m.Slicer.same("0.2", "0.3"))
    check("same Gyroid case", m.Slicer.same("gyroid", "Gyroid"))
    check("same mm suffix", m.Slicer.same("0.4mm", "0.4"))
    check("same no cross units", not m.Slicer.same("5%", "5mm"))
    check("truthy on/ja/1", all(m.truthy(v) for v in ("on", "JA", "1", "true")))
    check("truthy off", not m.truthy("off"))
    k, e = m.manual_entry("retract_length[0]")
    check("manual_entry strips [0]", k == "retract_length" and e is not None)
    check("manual_entry unknown", m.manual_entry("no_such_key")[1] is None)
    check("suggest_keys typo", "fill_density" in m.suggest_keys("fill_densty"))
    hits = m.search_manual("bridge fan")
    check("search bridge fan", any("bridge" in h["key"] for h in hits[:5]), [h["key"] for h in hits[:5]])
    check("variants", m.Slicer._variants("retract_length") == ["retract_length", "retract_length[0]"]
          and m.Slicer._variants("a[1]") == ["a[1]", "a"])
    check("ambiguous detection", m.Slicer._ambiguous([(0.96, "a"), (0.955, "b")])
          and not m.Slicer._ambiguous([(1.0, "a"), (0.995, "b")]) and not m.Slicer._ambiguous([]))
    a, lk = m.Slicer.icon_zones(500, 100, 120, 96)
    check("icon zones 96 dpi", a == (476, 498, 100, 120) and lk == (452, 474, 100, 120), (a, lk))
    a, lk = m.Slicer.icon_zones(500, 100, 130, 216)
    check("icon zones 216 dpi", a == (446, 496, 100, 130) and lk == (392, 442, 100, 130), (a, lk))
    check("menu clean", m.Slicer._clean("&Export G-code…\tCtrl+G") == "Export G-code...")
    check("duration 1d 2h 5m 10s", m.Slicer.duration_s("1d 2h 5m 10s") == 93910)
    check("duration 25m", m.Slicer.duration_s("25m") == 1500 and m.Slicer.duration_s("n/a") is None)
    check("first number", m.Slicer._num("8.63 (163.63)") == 8.63 and m.Slicer._num("100%") == 100)


def offline_transform():
    """object_transform input rules: uniform scale, per-axis values, refused Z position / mixes."""
    P = m.Slicer.transform_plan
    check("plan position x/y", P(position={"x": 120, "Y": "80.5"}) ==
          [("position", "x", 120.0, False), ("position", "y", 80.5, False)])
    check("plan uniform scale", P(scale=110) == [("scale", "x", 110.0, True)])
    check("plan size per axis", P(size={"z": 20}) == [("size", "z", 20.0, False)])
    for bad in ({"position": {"z": 5}}, {"scale": 110, "size": {"x": 10}}, {"scale": 0}, {"size": {"q": 1}}, {}):
        try:
            P(**bad)
            check(f"plan refuses {bad}", False)
        except ValueError:
            check(f"plan refuses {bad}", True)


def offline_metrics():
    """Per-feature metrics of the synthetic file: 500 mm external perimeter at 100 mm/s = 5 s and
    45 mm3; 50 mm bridge at 25 mm/s = 2 s; totals = sums; PrusaSlicer estimate lines parsed."""
    import os, tempfile
    g = os.path.join(tempfile.mkdtemp(), "metrics.gcode")
    make_gcode(g, bridge=50.0)
    open(g, "a").write("; filament used [g] = 0.10\n; estimated printing time (normal mode) = 1m 0s\n")
    gc = os.path.join(os.path.dirname(g), "comp.gcode")
    make_gcode(gc, bridge=50.0)
    txt = open(gc).read().replace("; prusaslicer_config = end", "; used_filament_compensation = 0.95\n; prusaslicer_config = end")
    open(gc, "w").write(txt)
    rc = m.gcode_toolpath_metrics(gc)
    epc = next(x for x in rc["features"] if x["feature"] == "External perimeter")
    check("metrics: used_filament_compensation 0.95 applied, raw E kept", rc["total"]["used_filament_compensation"] == 0.95
          and epc["gcode_e_m"] == 0.019 and epc["filament_mm3"] == round(45 * 0.95), (epc, rc["total"]))
    r = m.gcode_toolpath_metrics(g)
    f = {x["feature"]: x for x in r["features"]}
    ep = f.get("External perimeter", {})
    check("metrics: external perimeter 0.5 m, 5 s, 45 mm3", ep.get("length_m") == 0.5 and ep.get("time_s") == 5
          and ep.get("filament_mm3") == 45 and ep.get("filament_g") == 0.06, ep)
    check("metrics: bridge 50 mm at 25 mm/s = 2 s", f.get("Bridge infill", {}).get("time_s") == 2, f.get("Bridge infill"))
    check("metrics: travel and start / end G-code booked separately", "Travel" in f and "Start / end G-code" in f, list(f))
    check("metrics: totals = sum of features", r["total"]["time_s"] == sum(x["time_s"] for x in r["features"])
          and abs(sum(x["time_pct"] for x in r["features"]) - 100) < 1, r["total"])
    check("metrics: PrusaSlicer estimate parsed", r["prusaslicer"]["prusaslicer_time_s"] == 60
          and r["prusaslicer"]["prusaslicer_filament_g"] == 0.10 and "time_ratio" in r["prusaslicer"], r["prusaslicer"])


def offline_snapcache():
    """Page planning of fast captures: orange or uncached pages live, the rest from the cache;
    a modified preset with no orange label seen is read completely."""
    P = m.Slicer.plan_pages
    pages = ["General", "Infill", "Speed"]
    check("snapcache: clean preset, all cached", P(pages, set(), {"General": 1, "Infill": 1, "Speed": 1}, False)
          == ([], pages))
    check("snapcache: orange page read live", P(pages, {"Infill"}, {"General": 1, "Infill": 1, "Speed": 1}, True)
          == (["Infill"], ["General", "Speed"]))
    check("snapcache: uncached page read live", P(pages, set(), {"General": 1}, False) == (["Infill", "Speed"], ["General"]))
    check("snapcache: modified but no colour seen = read all", P(pages, set(), {"General": 1, "Infill": 1, "Speed": 1}, True)
          == (pages, []))


def offline_start():
    """prusa-slicer.exe (the GUI, not the console variant) is found on this PC."""
    exe = m.find_prusaslicer_exe()
    if exe is None:
        print("[SKIP] start offline: PrusaSlicer not installed here")
        return
    check("start: GUI exe found", m.Path(exe).exists() and m.Path(exe).name.lower() == "prusa-slicer.exe", exe)


def offline_jobinfo():
    """job_info() of this process: a clean dict (in_job bool; flags only when in a job), and the
    empty-session title gives project None instead of the window title (T6 finding)."""
    j = m.job_info()
    check("start: job_info readable", isinstance(j.get("in_job"), bool)
          and (not j["in_job"] or "kill_on_close" in j), j)


def offline_no_autostart():
    """Nothing starts PrusaSlicer by itself: building the server and listing the tools never calls
    start_prusaslicer; the 'not running' answer says to start it only when the task needs it."""
    import asyncio
    calls = []
    real = m.start_prusaslicer
    m.start_prusaslicer = lambda *a, **k: calls.append(a) or {"ok": False}
    try:
        tools = asyncio.run(m.build_server().list_tools())
    finally:
        m.start_prusaslicer = real
    check("no autostart: server build + tool list start nothing", not calls and len(tools) > 40, len(calls))
    check("no autostart: not-running message = only on demand", "Only if" in m.NOT_RUNNING["message"]
          and "prusaslicer_start" in m.NOT_RUNNING["message"])


def offline_diagnose():
    """Defect diagnosis (#21): every key in the table exists in the manual, names / aliases / free
    text match, proposals follow the step and unit, only the two most likely causes go into the
    batch, unknown defects list the known ones, the newest feedback entry is used without a defect."""
    import os, tempfile
    keys = [ch["key"] for d in m.DEFECTS.values() for c in d["causes"] for ch in c.get("changes", [])]
    check("diagnose: every table key is in the manual", all(m.manual_entry(k)[1] for k in keys),
          [k for k in keys if not m.manual_entry(k)[1]])
    check("diagnose: every cause has a change or a manual action",
          all(c.get("changes") or c.get("manual") for d in m.DEFECTS.values() for c in d["causes"]))
    cases = {"stringing": "stringing", "Strings everywhere": "stringing", "curling corners": "warping",
             "ghosting": "ringing", "layer separation": "weak_layers", "overhang": "curling_overhangs",
             "elephant-foot": "elephant_foot", "xyz123": None}
    got = {t: m.match_defect(t) for t in cases}
    check("diagnose: names, aliases and free text match", got == cases, got)
    pv = m.propose_value
    check("diagnose: proposals follow step and unit",
          (pv({"dir": "down", "step": 5}, "215"), pv({"dir": "up", "step": 5}, "15%"),
           pv({"dir": "up", "step": 0.02}, "1"), pv({"dir": "down", "step": 0.1}, "1"),
           pv({"dir": "on"}, "off"), pv({"dir": "on"}, "on"), pv({"dir": "set", "value": "5"}, "0"),
           pv({"dir": "down", "step": 5}, "2"), pv({"dir": "check"}, "1.75"), pv({"dir": "up", "step": 1}, "nil"))
          == ("210", "20%", "1.02", "0.9", "on", None, "5", "0", None, None))
    cur = {"temperature": "215", "retract_length": "0.8", "retract_speed": "35",
           "avoid_crossing_perimeters": "off", "wipe": "on"}
    r = m.diagnose_defect("stringing", cur)
    check("diagnose: batch = causes 1 and 2 only", r["ok"] and r["proposed_batch"] ==
          {"temperature": "210", "retract_length": "1.0", "retract_speed": "40"}, r.get("proposed_batch"))
    check("diagnose: cause 3 proposal shown but not batched", any(c.get("proposed") == "on" for c in
                                                                 r["causes"][2]["changes"]))
    cur.update(filament_retract_length="N/A", filament_retract_speed="40", filament_wipe="on")
    r = m.diagnose_defect("stringing", cur)
    rows = {c["key"]: c for x in r["causes"] for c in x.get("changes", [])}
    check("diagnose: active filament override is used, inactive one is not",
          r["proposed_batch"] == {"temperature": "210", "retract_length": "1.0", "filament_retract_speed": "45"}
          and "retract_speed" not in rows and "proposed" not in rows["filament_wipe"]
          and "overrides" in rows["filament_retract_speed"]["note"], r.get("proposed_batch"))
    check("diagnose: override keys are read too", m.diagnosis_keys("stringing")[:4] ==
          ["temperature", "retract_length", "filament_retract_length", "retract_speed"], m.diagnosis_keys("stringing"))
    r = m.diagnose_defect("xyz123")
    check("diagnose: unknown defect lists the known ones", not r["ok"] and len(r["known"]) == len(m.DEFECTS), r)
    d = tempfile.mkdtemp()
    old = m.Slicer.FEEDBACK_FILE
    m.Slicer.FEEDBACK_FILE = m.Path(os.path.join(d, "fb.jsonl"))
    try:
        r = m.diagnose_print(None, read_live=False)
        check("diagnose: no defect + no feedback = clean error", not r["ok"] and "known" in r, r)
        with open(m.Slicer.FEEDBACK_FILE, "w", encoding="utf-8") as f:
            f.write(m.json.dumps({"created": "2026-11-01 10:00:00", "project": "a", "rating": 2, "issues": ["warping"]}) + "\n")
            f.write(m.json.dumps({"created": "2026-11-20 10:00:00", "project": "b", "rating": 3, "issues": ["Strings"]}) + "\n")
            f.write(m.json.dumps({"created": "2026-11-21 10:00:00", "project": "c", "rating": 5}) + "\n")
        r = m.diagnose_print(None, read_live=False)
        check("diagnose: newest feedback issue used, earlier print attached", r["ok"] and r["defect"] == "stringing"
              and "2026-11-20" in r["source"] and len(r["seen_before"]) == 1 and r["live_values"] == "not read", r)
    finally:
        m.Slicer.FEEDBACK_FILE = old


def offline_ini():
    """.ini profiles (#22): GUI notation converted (on / off, choice labels, %, per-extruder element),
    text / unknown / multi-line values skipped with a reason, every other base line kept exactly,
    sorted keys and a '#' header; snapshot values on top without rounding noise."""
    import os, tempfile
    d = tempfile.mkdtemp()
    base = os.path.join(d, "base.ini")
    lines = {"fill_density": "15%", "ironing": "0", "seam_position": "aligned", "retract_length": "0.7,0.7",
             "perimeter_speed": "45", "start_gcode": "G28 ; home\\nG1 Z5", "fill_pattern": "grid",
             "printer_notes": "PRINTER_VENDOR_PRUSA3D", "wipe": "1,1"}
    open(base, "w").write("# generated by PrusaSlicer 2.9.7\n" + "\n".join(f"{k} = {v}" for k, v in lines.items()) + "\n")
    ov = {"fill_density": "20%", "ironing": "on", "seam_position": "Rear", "retract_length[1]": "0.9",
          "perimeter_speed": "fast", "printer_notes": "x", "no_such_key": "1", "wipe": "off"}
    r = m.ini_profile("t1", base, ov, validate=False, out_dir=d)
    cfg, kind = m.read_config_file(r["file"])
    want = dict(lines, fill_density="20%", ironing="1", seam_position="rear", retract_length="0.7,0.9", wipe="0,1")
    check("ini: GUI notation converted, rest of the base kept exactly", kind == "ini" and cfg == want,
          {k: (cfg.get(k), v) for k, v in want.items() if cfg.get(k) != v})
    sk = {x["key"]: x["reason"] for x in r["skipped"]}
    check("ini: number / text / unknown values skipped with a reason", set(sk) == {"perimeter_speed", "printer_notes",
          "no_such_key"} and "number" in sk["perimeter_speed"] and "not converted" in sk["printer_notes"], sk)
    txt = open(r["file"], encoding="utf-8").read().splitlines()
    body = [ln for ln in txt if not ln.startswith("#")]
    check("ini: '#' header + sorted key lines", txt[0].startswith("# generated by SliceMate-mcp")
          and body == sorted(body) and len(body) == len(lines), txt[:4])
    check("ini: changes listed with base and new value", {c["key"]: (c["base"], c["new"]) for c in r["changed"]}
          == {"fill_density": ("15%", "20%"), "ironing": ("0", "1"), "seam_position": ("aligned", "rear"),
              "retract_length": ("0.7,0.7", "0.7,0.9"), "wipe": ("1,1", "0,1")}, r["changed"])
    old = m.Slicer.SNAP_DIR
    m.Slicer.SNAP_DIR = m.Path(d)
    try:
        snap = {"values": {"perimeter_speed": {"value": "45.0"}, "fill_pattern": {"value": "Gyroid"},
                           "start_gcode": {"value": "G28\nG1 Z5", "multiline": True},
                           "printer_notes": {"value": "PRINTER_VENDOR_PRUSA3D"}}}
        open(os.path.join(d, "s1.json"), "w").write(m.json.dumps(snap))
        r = m.ini_profile("t2", base, None, snapshot="s1", validate=False, out_dir=d)
        check("ini: snapshot on top, rounding / unchanged text / multi-line not reported",
              [c["key"] for c in r["changed"]] == ["fill_pattern"] and r["skipped"] == []
              and m.read_config_file(r["file"])[0]["start_gcode"] == lines["start_gcode"], (r["changed"], r["skipped"]))
    finally:
        m.Slicer.SNAP_DIR = old
    g = os.path.join(d, "x.gcode")
    make_gcode(g)
    cfg, kind = m.read_config_file(g)
    check("ini: config block of a G-code export read as base", kind == "gcode" and cfg.get("filament_type") == "ASA", kind)


def offline_inspect():
    """Print file inspection (#31): header / summary / objects / thumbnails of a synthetic export,
    risk check bound to the exact file version (a change voids it, the upload result shows it),
    a project .3mf without estimates, .bgcode refused cleanly."""
    import os, tempfile, zipfile
    d = tempfile.mkdtemp()
    g = os.path.join(d, "part.gcode")
    make_gcode(g)
    body = open(g).read()
    head = ("; generated by PrusaSlicer 2.9.7 on 2026-11-28 at 20:22:43 UTC\n; thumbnail_QOI begin 16x16 480\n"
            "; thumbnail_QOI end\n; thumbnail begin 313x173 31000\n; thumbnail end\n")
    summ = ('; max_layer_z = 0.8\n; objects_info = {"objects":[{"name":"ring","polygon":[[0,0],[1,1]]},'
            '{"name":"ring copy","polygon":[[0,0]]}]}\n; filament used [g] = 12.5\n; filament cost = 0.25\n'
            "; estimated printing time (normal mode) = 1h 2m 3s\n\n")
    open(g, "w").write(head + body.replace("; prusaslicer_config = begin", summ + "; prusaslicer_config = begin"))
    r = m.inspect_print_file(g)
    check("inspect: header, presets, estimates, objects, thumbnails", r["ok"] and r["kind"] == "gcode"
          and r["generated_by"].startswith("generated by PrusaSlicer 2.9.7") and r["objects"] == ["ring", "ring copy"]
          and r["thumbnails"] == ["16x16 QOI", "313x173 PNG"] and r["estimates"]["filament used [g]"] == "12.5"
          and r["estimates"]["estimated printing time (normal mode)"] == "1h 2m 3s"
          and r["settings"]["filament_type"] == "ASA" and "objects_info" not in r["estimates"], r)
    check("inspect: no risk check yet for this version", r["risk_check"]["checked"] is None, r["risk_check"])
    m.gcode_risk_report(g)
    r = m.inspect_print_file(g)
    check("inspect: risk check of exactly this version shown", r["risk_check"]["checked"]
          and r["risk_check"]["summary"]["high"] >= 1 and any("bridges" in f.lower() for f in r["risk_check"]["findings"]),
          r["risk_check"])
    time.sleep(0.05)
    open(g, "a").write("; changed\n")
    check("inspect: a changed file needs a new risk check", m.inspect_print_file(g)["risk_check"]["checked"] is None)
    cfg = os.path.join(d, "prusalink.json")
    open(cfg, "w").write(m.json.dumps({"host": "127.0.0.1:1", "printer_control": True, "control_code": False}))
    old = m.PRUSALINK_FILE
    m.PRUSALINK_FILE = m.Path(cfg)
    try:
        m.gcode_risk_report(g)
        r = m.link_upload(g)  # no confirm: stops at the gate, nothing is sent
        check("inspect: upload confirmation shows the risk check", r.get("needs_confirmation")
              and r["risk_check"]["checked"], r)
    finally:
        m.PRUSALINK_FILE = old
    p3 = os.path.join(d, "proj.3mf")
    with zipfile.ZipFile(p3, "w") as z:
        z.writestr("Metadata/Slic3r_PE.config", "; generated by PrusaSlicer 2.9.7\n; layer_height = 0.2\n"
                                               "; printer_model = COREONE\n; fill_density = 15%\n")
        z.writestr("Metadata/Slic3r_PE_model.config", '<?xml version="1.0"?><config><object id="1">'
                   '<metadata type="object" key="name" value="raindeer.stl"/></object></config>')
        z.writestr("Metadata/thumbnail.png", b"x")
    r = m.inspect_print_file(p3)
    check("inspect: project .3mf (settings, objects, no estimates)", r["ok"] and r["kind"] == "project"
          and r["objects"] == ["raindeer.stl"] and r["settings"]["fill_density"] == "15%" and r["thumbnail"]
          and "estimates" not in r, r)
    b = os.path.join(d, "x.bgcode")
    open(b, "wb").write(b"GCDE" + b"\0" * 20)
    r = m.inspect_print_file(b)
    check("inspect: .bgcode refused with a clear reason", not r["ok"] and "binary" in r["error"], r)


def offline_filaments():
    """Filament database (#23) on a synthetic PrusaSlicer folder: inheritance left to right then own
    values, abstract '*' sections hidden, variant filter, grouping by base name, user presets
    (with a system parent) first, material / vendor / word filters."""
    import os, tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "vendor"))
    os.makedirs(os.path.join(d, "filament"))
    open(os.path.join(d, "vendor", "PrusaResearch.ini"), "w").write(
        "[vendor]\nname = Prusa Research\n\n[filament:*common*]\nfilament_diameter = 1.75\ntemperature = 200\n\n"
        "[filament:*PLA*]\ninherits = *common*\nfilament_type = PLA\ntemperature = 210\nbed_temperature = 60\n\n"
        "[filament:*PLAC1*]\nbed_temperature = 65\n\n"
        "[filament:Prusament PLA]\ninherits = *PLA*\nfilament_vendor = Prusa Polymers\ntemperature = 215\n"
        "filament_cost = 27.99\nfilament_density = 1.24\n\n"
        "[filament:Prusament PLA @COREONE]\ninherits = Prusament PLA; *PLAC1*\n\n"
        "[filament:Prusament PLA @COREONE HF0.4]\ninherits = Prusament PLA @COREONE\nfilament_max_volumetric_speed = 25\n\n"
        "[filament:Prusament PETG]\ninherits = *common*\nfilament_type = PETG\nfilament_vendor = Prusa Polymers\n"
        "temperature = 240\n\n[printer:Some printer]\ntemperature = 999\n")
    open(os.path.join(d, "filament", "My ePLA.ini"), "w").write(
        "# generated by PrusaSlicer 2.9.7\nfilament_type = PLA\nfilament_vendor = Formfutura\ntemperature = 215\n"
        "filament_settings_id = \"\"\ninherits = \n")
    open(os.path.join(d, "filament", "Tuned Prusament.ini"), "w").write("inherits = Prusament PLA\ntemperature = 205\n")
    r = m.filament_search("prusament pla", variant="COREONE HF0.4", base=d)
    f = {x["name"]: x for x in r["filaments"]}
    hf = f.get("Prusament PLA @COREONE HF0.4", {})
    check("filaments: inheritance (parents left to right, then own values)", hf.get("temperature") == "215"
          and hf.get("bed_temperature") == "65" and hf.get("diameter") == "1.75" and hf.get("max_volumetric_speed") == "25"
          and hf.get("vendor") == "Prusa Polymers", hf)
    check("filaments: variant filter keeps only that printer variant (+ user presets)",
          set(f) == {"Prusament PLA @COREONE HF0.4", "Tuned Prusament"}, sorted(f))
    r = m.filament_search(None, base=d, limit=50)
    names = [x["name"] for x in r["filaments"]]
    check("filaments: grouped by base name, abstract hidden, user presets first",
          names == ["My ePLA", "Tuned Prusament", "Prusament PLA", "Prusament PETG"]
          and r["filaments"][2]["variants"] == ["COREONE", "COREONE HF0.4"], names)
    tuned = r["filaments"][1]
    check("filaments: user preset with a system parent inherits the rest", tuned["temperature"] == "205"
          and tuned.get("cost") == "27.99" and tuned["source"] == "user", tuned)
    check("filaments: material and vendor filters", [x["name"] for x in m.filament_search(material="PETG", base=d)["filaments"]]
          == ["Prusament PETG"] and [x["name"] for x in m.filament_search(vendor="formfutura", base=d)["filaments"]] == ["My ePLA"])


def offline_recommend():
    """Profile recommendation (#36) on a synthetic PrusaSlicer folder: purpose words matched, your
    presets of the material first, system profiles of the printer family, print preset of the right
    family / variant / closest layer height, live values that already fit stay out of the batch,
    vase mode puts spiral_vase last, unknown purpose refused, nothing written."""
    import os, tempfile
    d = tempfile.mkdtemp()
    for sub in ("vendor", "filament", "print"):
        os.makedirs(os.path.join(d, sub))
    open(os.path.join(d, "vendor", "PrusaResearch.ini"), "w").write(
        "[filament:*ASA*]\nfilament_type = ASA\n\n[filament:Prusament ASA]\ninherits = *ASA*\n\n"
        "[filament:Prusament ASA @COREONE]\ninherits = Prusament ASA\n\n[filament:Prusament ASA @MK4S]\n"
        "inherits = Prusament ASA\n\n[filament:Acme ASA @COREONE 0.6]\ninherits = *ASA*\n\n"
        "[filament:Acme ASA @COREONE HF0.4]\ninherits = *ASA*\n\n[filament:Acme ASA @COREONE]\n"
        "inherits = Prusament ASA\n\n[filament:Generic FLEX @COREONE]\nfilament_type = FLEX\n\n"
        "[print:*common*]\nperimeters = 2\n\n[print:0.20mm STRUCTURAL @COREONE 0.4]\n\n"
        "[print:0.25mm STRUCTURAL @COREONE HF0.4]\n\n[print:0.15mm STRUCTURAL @COREONE HF0.4]\n\n"
        "[print:0.20mm STRUCTURAL @MK4S HF0.4]\n\n[print:0.28mm DRAFT @COREONE HF0.4]\n\n"
        "[print:0.20mm BALANCED @COREONE HF0.4]\n")
    open(os.path.join(d, "filament", "FormFutura ApolloX ASA.ini"), "w").write("filament_type = ASA\n")
    open(os.path.join(d, "filament", "FormFutura PythonFlex TPU.ini"), "w").write("filament_type = FLEX\n")
    open(os.path.join(d, "PrusaSlicer.ini"), "w").write(
        "[presets]\nfilament = FormFutura ApolloX ASA\nprint = 0.20mm BALANCED @COREONE HF0.4\n"
        "printer = Prusa CORE One HF0.4 nozzle\n\n[other]\nprint = wrong\n")
    check("recommend: variant from PrusaSlicer.ini [presets]", m.current_variant(d) == "COREONE HF0.4",
          m.current_variant(d))
    check("recommend: purpose words matched", [m.match_purpose(w) for w in
          ("strong", "for my garden", "a soft TPU bumper", "lampshade", "quick test fit", "xyzzy")]
          == ["strong", "outdoor", "flexible", "vase", "draft", None])
    r = m.recommend_profile("outdoor", base=d)
    asa = r["materials"][0]
    check("recommend: your presets first; system: exact variant else the plain one, Prusament first",
          r["materials"][0]["material"] == "ASA" and asa["your_presets"] == ["FormFutura ApolloX ASA"]
          and asa["system_profiles"] == ["Prusament ASA @COREONE", "Acme ASA @COREONE HF0.4"], asa)
    r = m.recommend_profile("strong", base=d)
    check("recommend: preset family + variant + closest layer height",
          r["print_preset"] == "0.15mm STRUCTURAL @COREONE HF0.4" or r["print_preset"] == "0.25mm STRUCTURAL @COREONE HF0.4",
          r["print_preset"])
    check("recommend: ties broken by name (stable)", r["print_preset"] == "0.15mm STRUCTURAL @COREONE HF0.4", r["print_preset"])
    cur = {"perimeters": "4", "top_solid_layers": "3", "bottom_solid_layers": "4", "fill_density": "25 %",
           "fill_pattern": "gyroid"}
    r = m.recommend_profile("strong", current=cur, base=d)
    check("recommend: values that already fit stay out of the batch", r["proposed_batch"] == {"top_solid_layers": "5"}
          and all("why" in x for x in r["settings"]), r.get("proposed_batch"))
    r = m.recommend_profile("vase", base=d)
    check("recommend: vase mode sets spiral_vase last", list(r["proposed_batch"])[-1] == "spiral_vase"
          and r["proposed_batch"]["perimeters"] == "1", r["proposed_batch"])
    r = m.recommend_profile("flexible", material="TPU", base=d)
    check("recommend: TPU is PrusaSlicer's FLEX", r["materials"][0]["material"] == "FLEX"
          and r["materials"][0]["your_presets"] == ["FormFutura PythonFlex TPU"]
          and r["materials"][0]["system_profiles"] == ["Generic FLEX @COREONE"] and "warning" not in r, r["materials"])
    r = m.recommend_profile("strong", variant="XL HF0.4", base=d)
    check("recommend: no preset for an unknown variant is said, not guessed", r["print_preset"].startswith("no STRUCTURAL"),
          r["print_preset"])
    r = m.recommend_profile("visual", material="PC", base=d)
    check("recommend: unusual material warned", "warning" in r, r.get("warning"))
    bad = m.recommend_profile("xyzzy", base=d)
    check("recommend: unknown purpose refused with the list", not bad["ok"] and "strong" in bad["known"], bad)
    check("recommend: nothing written", sorted(os.listdir(os.path.join(d, "print"))) == [], os.listdir(d))


def cube_stl(path, a=20.0):
    """ASCII STL of an a x a x a mm cube standing on Z = 0 (12 triangles)."""
    v = [(x, y, z) for x in (0, a) for y in (0, a) for z in (0, a)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    out, c = ["solid cube"], a / 2
    for f in faces:
        for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
            p0, p1, p2 = (v[i] for i in t)
            u = [p1[k] - p0[k] for k in range(3)]
            w = [p2[k] - p0[k] for k in range(3)]
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            # Counter-clockwise seen from outside (STL rule): flip if the normal points inwards.
            if sum(n[k] * (p0[k] - c) for k in range(3)) < 0:
                t = (t[0], t[2], t[1])
            out += ["facet normal 0 0 0", " outer loop"] + [f"  vertex {v[i][0]} {v[i][1]} {v[i][2]}" for i in t] \
                   + [" endloop", "endfacet"]
    open(path, "w").write("\n".join(out + ["endsolid cube"]) + "\n")


def offline_slicefile():
    """CLI slicing (#25) without running PrusaSlicer: the isolated command line, the forced ini
    values (no post-process scripts, ASCII), refused inputs and outputs."""
    import os, tempfile
    d = tempfile.mkdtemp()
    cmd = m.slice_command("ps.exe", "T\\data", "T\\s.ini", "a.stl", "o.gcode", copies=3, scale="120%", rotate_z=45)
    check("slicefile: isolated command (own data dir, load, export, output, transforms)",
          cmd[:9] == ["ps.exe", "--datadir", "T\\data", "--load", "T\\s.ini", "--export-gcode", "--output", "o.gcode",
                      "--loglevel"] and "--single-instance" not in cmd and cmd[-1] == "a.stl"
          and cmd[cmd.index("--duplicate") + 1] == "3" and cmd[cmd.index("--scale") + 1] == "120%"
          and cmd[cmd.index("--rotate") + 1] == "45.0", cmd)
    check("slicefile: no transform options by default", m.slice_command("x", "d", "i", "a.stl", "o.gcode")[-3:]
          == ["--loglevel", "1", "a.stl"])
    ini = os.path.join(d, "s.ini")
    open(ini, "w").write("# head\nbinary_gcode = 1\nfill_density = 15%\npost_process = C:\\evil.exe\n")
    m._force_ini(ini, m.SLICE_FORCED)
    cfg, _ = m.read_config_file(ini)
    check("slicefile: post_process emptied, ASCII forced, rest kept", cfg.get("binary_gcode") == "0"
          and "evil" not in open(ini).read() and cfg.get("fill_density") == "15%"
          and "post_process = " in open(ini).read(), open(ini).read())
    for bad, err in ((os.path.join(d, "nope.stl"), FileNotFoundError), (ini, ValueError)):
        try:
            m.slice_file(bad, config=ini)
            check(f"slicefile: refused {os.path.basename(bad)}", False)
        except FileNotFoundError as e:
            # Off this PC prusa-slicer-console may be missing: that is a clean refusal too.
            check(f"slicefile: refused {os.path.basename(bad)}", err is FileNotFoundError or "console" in str(e), e)
        except ValueError as e:
            check(f"slicefile: refused {os.path.basename(bad)}", err is ValueError, e)
    stl = os.path.join(d, "cube.stl")
    cube_stl(stl)
    exists = os.path.join(d, "exists.gcode")
    open(exists, "w").write(";")
    try:
        m.slice_file(stl, config=ini, out=exists)
        check("slicefile: existing output is never overwritten", False)
    except (ValueError, FileNotFoundError) as e:
        check("slicefile: existing output is never overwritten", "overwritten" in str(e) or "console" in str(e), e)


def offline_verify():
    """Verified slicing (#37): config comparison (numbers, quotes, missing keys), a CLI result
    with a dropped value is not ok, the forced values are checked, binary G-code refused, the
    GUI-notation check of gcode_verify (converted with the file's own config), unconvertible
    values reported as skipped."""
    import os, tempfile
    cfg = {"fill_density": "20%", "perimeters": "3", "post_process": "", "notes": '"hi"', "layer_height": "0.20"}
    v = m.verify_config(cfg, {"fill_density": "20%", "perimeters": "4", "post_process": "", "notes": "hi",
                              "layer_height": "0.2", "ironing": "1"})
    check("verify: matched, mismatch, missing (numbers and quotes compared sensibly)", not v["ok"]
          and sorted(v["matched"]) == ["fill_density", "layer_height", "notes", "post_process"]
          and v["mismatches"] == [{"key": "perimeters", "expected": "4", "actual": "3"}] and v["missing"] == ["ironing"], v)
    d = tempfile.mkdtemp()
    g = os.path.join(d, "s.gcode")
    make_gcode(g, brim=0, maxflow=15)
    ok = m.verify_slice(g, [{"key": "brim_width", "new": "0"}], {"filament_max_volumetric_speed": "15"})
    check("verify: slice with every value = ok", ok["ok"] and ok["checked"] == 2, ok)
    bad = m.verify_slice(g, [{"key": "brim_width", "new": "5"}], m.SLICE_FORCED)
    check("verify: dropped change and missing forced values are reported", not bad["ok"]
          and bad["mismatches"][0]["key"] == "brim_width" and sorted(bad["missing"]) == ["binary_gcode", "post_process"], bad)
    b = os.path.join(d, "b.gcode")
    open(b, "wb").write(b"GCDE" + b"\0" * 64)
    check("verify: binary G-code cannot be verified", not m.verify_slice(b, [{"key": "brim_width", "new": "0"}])["ok"])

    class Done:
        """Stands in for a finished CLI process."""
        returncode = 0
    log = os.path.join(d, "cli.log")
    open(log, "w").write("")
    m.SLICE_JOBS["vt"] = {"state": "running", "output": g, "changed": [{"key": "brim_width", "new": "5"}],
                          "forced": {}, "_proc": Done(), "_t0": 0, "_tmp": os.path.join(d, "gone"), "_log": log,
                          "_expect": {"filament_max_volumetric_speed": "15"}}
    r = m._slice_finish("vt")
    check("verify: a finished slice that misses a value is not ok", r["state"] == "done" and not r["ok"]
          and "verified" in r and r["verified"]["mismatches"][0]["key"] == "brim_width"
          and "filament_max_volumetric_speed" in r["verified"]["matched"] and "_expect" not in r, r)
    m.SLICE_JOBS.pop("vt", None)
    r = m.gcode_verify(g, {"brim_width": "0", "filament_max_volumetric_speed": "15"})
    check("verify: GUI notation checked against the file", r["ok"] and r["checked"] == 2, r)
    r = m.gcode_verify(g, {"brim_width": "3", "filament_type": "PLA"})
    check("verify: wrong value and unconvertible text reported", not r["ok"] and r["mismatches"][0]["key"] == "brim_width"
          and r["skipped"][0]["key"] == "filament_type", r)


def offline_layer_image():
    """Layer picture (#38) on a synthetic 3-layer G-code: layer count, layer by number and by z,
    known lines land on the expected pixels in PrusaSlicer's colours (outer wall, infill, a G3 arc
    as bridge), the layer below in grey, empty background, start G-code left out, bad input refused."""
    import os, tempfile, math
    d = tempfile.mkdtemp()
    g = os.path.join(d, "layers.gcode")
    sq = ["G1 X10 Y10 F3000", "G1 X30 Y10 E1", "G1 X30 Y30 E1", "G1 X10 Y30 E1", "G1 X10 Y10 E1"]
    lines = (["; generated by PrusaSlicer 2.9.7 (synthetic test)", "M83", "G90", ";TYPE:Custom", "G1 X0 Y0 E5",
              ";LAYER_CHANGE", ";Z:0.2", ";HEIGHT:0.2", "G1 Z0.2", ";TYPE:External perimeter", ";WIDTH:0.45"] + sq
             + [";TYPE:Internal infill", "G1 X12 Y28", "G1 X28 Y28 E1",
                ";LAYER_CHANGE", ";Z:0.4", ";HEIGHT:0.2", "G1 Z0.4", ";TYPE:External perimeter"] + sq
             + [";TYPE:Internal infill", "G1 X12 Y12", "G1 X28 Y28 E1", ";TYPE:Bridge infill", "G1 X20 Y12",
                "G3 X28 Y20 I0 J8 E0.5", ";LAYER_CHANGE", ";Z:0.6", ";HEIGHT:0.2", "G1 Z0.6", ";TYPE:Perimeter",
                "G1 X10 Y10", "G1 X12 Y10 E0.1", ";TYPE:Custom", "G1 X0 Y200 F9000"])
    open(g, "w").write("\n".join(lines) + "\n")
    check("layer image: layers counted", m.count_layers(g) == 3, m.count_layers(g))
    n, z, cur, below, total = m.layer_moves(g, z=0.35)
    check("layer image: z picks the first layer at or above it", n == 2 and abs(z - 0.4) < 1e-9 and total == 3
          and len(below) == 5, (n, z, len(below)))
    check("layer image: middle layer by default, start G-code left out", m.layer_moves(g)[0] == 1
          and all(mv.feature != "Custom" for mv in m.layer_moves(g, 1)[2]))
    old = m.LAYER_DIR
    m.LAYER_DIR = m.Path(d) / "previews"
    try:
        png, info = m.layer_image(g, layer=2, width=600)
    finally:
        m.LAYER_DIR = old
    w, h = info["size_px"]
    x0, y0, x1, y1 = info["box_mm"]
    sc = info["px_per_mm"]
    _, _, bgra, _ = m.render_layer(cur, below, 600)

    def px(x, y):
        """RGB of the pixel at bed position (x, y) mm."""
        o = (int((y1 - y) * sc) * w + int((x - x0) * sc)) * 4
        return (bgra[o + 2], bgra[o + 1], bgra[o])
    a = math.radians(-45)
    check("layer image: outer wall orange, infill dark red, G3 arc drawn as a curve (bridge blue)",
          px(20, 10) == m.LAYER_COLORS["External perimeter"] and px(20, 20) == m.LAYER_COLORS["Internal infill"]
          and px(20 + 8 * math.cos(a), 20 + 8 * math.sin(a)) == m.LAYER_COLORS["Bridge infill"],
          (px(20, 10), px(20, 20), px(25.66, 14.34)))
    check("layer image: layer below grey, empty area background", px(16, 28) == m.LAYER_BELOW and px(15, 22) == m.LAYER_BG,
          (px(16, 28), px(15, 22)))
    f = info["features"]
    check("layer image: PNG written, length per feature (arc = quarter circle)", png[:8] == b"\x89PNG\r\n\x1a\n"
          and os.path.exists(info["image"]) and abs(f["External perimeter"]["length_mm"] - 80.0) < 0.1
          and abs(f["Bridge infill"]["length_mm"] - 2 * math.pi * 8 / 4) < 0.1 and info["layer"] == 2 and info["layers"] == 3, f)
    for bad in ({"layer": 0}, {"layer": 9}, {"z": 5.0}):
        try:
            m.layer_moves(g, **bad)
            check(f"layer image: refused {bad}", False)
        except ValueError:
            check(f"layer image: refused {bad}", True)


def prism_tris(poly, h):
    """Closed triangle mesh of a vertical prism over a convex polygon [(x, y)], Z 0..h."""
    out, n = [], len(poly)
    cx, cy = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        a0, b0, a1, b1 = (a[0], a[1], 0.0), (b[0], b[1], 0.0), (a[0], a[1], h), (b[0], b[1], h)
        out += [(a0, b0, b1), (a0, b1, a1), ((cx, cy, 0.0), b0, a0), ((cx, cy, h), a1, b1)]
    return out


def offline_printability():
    """Printability check (#39) on synthetic prisms: a 0.3 mm wall = high, 0.6 mm (also at 45 deg)
    = medium, 0.85 / 1.2 mm walls, a thick block and a cylinder = nothing (no false positives on
    straight or curved outlines, independent of the scanline phase), a 1 x 1 mm pin = small island,
    Z range merged over the cuts, the interval helpers."""
    import math
    def strip(t, length, deg, ox=5.0, oy=5.0):
        """Rectangle t x length rotated by deg around (ox, oy)."""
        c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return [(x * c - y * s_ + ox, x * s_ + y * c + oy) for x, y in ((0, 0), (length, 0), (length, t), (0, t))]
    circ = [(10 * math.cos(2 * math.pi * k / 96) + 15, 10 * math.sin(2 * math.pi * k / 96) + 15) for k in range(96)]
    objs = [{"name": n, "triangles": prism_tris(p, 5.0)} for n, p in (
        ("wall 0.3", strip(0.3, 10, 0)), ("wall 0.6", strip(0.6, 15, 0)), ("wall 0.6 at 45 deg", strip(0.6, 15, 45)),
        ("wall 0.85", strip(0.85, 15, 0, 5.0, 5.031)), ("wall 0.85 rotated", strip(0.85, 15, 90, 5.013, 5.0)),
        ("wall 1.2 at 45 deg", strip(1.2, 15, 45)), ("block 20", strip(20, 20, 0)), ("cylinder r10", circ),
        ("pin 1 x 1", strip(1, 1, 0)))]
    r = m.printability_check(objs, 0.4)
    got = {o["name"]: o for o in r["objects"]}
    sev = lambda n: [(f["kind"], f["severity"]) for f in got[n]["findings"]]
    check("printability: 0.3 mm wall thinner than the nozzle = high", sev("wall 0.3") == [("thin wall", "high")], sev("wall 0.3"))
    check("printability: 0.6 mm wall = medium, also at 45 deg", sev("wall 0.6") == [("thin wall", "medium")]
          and sev("wall 0.6 at 45 deg") == [("thin wall", "medium")], (sev("wall 0.6"), sev("wall 0.6 at 45 deg")))
    clean = ("wall 0.85", "wall 0.85 rotated", "wall 1.2 at 45 deg", "block 20", "cylinder r10")
    check("printability: walls >= 2 x nozzle, block and cylinder have no findings",
          all(not got[n]["findings"] for n in clean), {n: sev(n) for n in clean})
    check("printability: 1 x 1 mm pin = small island", sev("pin 1 x 1") == [("small island", "medium")], sev("pin 1 x 1"))
    f = got["wall 0.6"]["findings"][0]
    check("printability: one finding over the whole height (cuts merged), area and place",
          f["z_from"] == 0.1 and f["z_to"] > 4 and f["cuts"] == got["wall 0.6"]["cuts"]
          and abs(f["area_mm2"] - 9.0) < 0.3 and abs(f["cx"] - 12.5) < 0.2, f)
    check("printability: interval helpers", m._merge([(3, 4), (0, 1), (0.5, 2)]) == [(0, 2), (3, 4)]
          and m._intersect([(0, 5), (6, 9)], [(4, 7)]) == [(4, 5), (6, 7)]
          and m._subtract([(0, 10)], [(2, 3), (5, 6)]) == [(0, 2), (3, 5), (6, 10)])


def offline_ranges():
    """Height ranges / layer height profile (#40) on a synthetic project: written in PrusaSlicer's
    layout (objects > range min_z / max_z > option opt_key, 'object_id=N|z;h;...'), extruder and
    layer_height added as the GUI does, everything else in the 3MF copied unchanged, a second call
    merges, bad requests refused (overlap, setting not allowed in a range, layer height outside the
    printer's limits, range above the object), the layer height check of a slice."""
    import os, tempfile, zipfile
    d = tempfile.mkdtemp()
    src = os.path.join(d, "proj.3mf")
    cfg = {"layer_height": "0.2", "min_layer_height": "0.07", "max_layer_height": "0.3", "nozzle_diameter": "0.4",
           "fill_density": "15%", "perimeters": "2"}
    sq = [(0, 0), (20, 0), (20, 20), (0, 20)]
    m.write_plate_3mf(src, [("cube", prism_tris(sq, 20.0)), ("low", prism_tris(sq, 5.0))], [(0, 10, 10), (1, 50, 10)], cfg)
    old = m.SLICE_DIR
    m.SLICE_DIR = m.Path(d) / "slices"
    try:
        r = m.layer_ranges_project([{"min_z": 2, "max_z": 4, "settings": {"layer_height": "0.1", "fill_density": "40%"}}],
                                   [[0, 0.2], [10, 0.15], [20, 0.2]], 0, src, "t")
        check("ranges: copy written", r["ok"] and os.path.exists(r["file"]) and r["file"] != src, r)
        z = zipfile.ZipFile(r["file"])
        rg = m.parse_ranges_xml(z.read(m.RANGES_FILE).decode())
        check("ranges: PrusaSlicer layout, extruder + layer_height as the GUI adds them",
              rg == {1: [(2.0, 4.0, {"extruder": "0", "layer_height": "0.1", "fill_density": "40%"})]}, rg)
        prof = z.read(m.HEIGHTS_FILE).decode()
        check("ranges: layer height profile line", prof == "object_id=1|0.000000;0.200000;10.000000;0.150000;20.000000;0.200000\n", prof)
        zs = zipfile.ZipFile(src)
        check("ranges: model, config and the rest copied unchanged", all(z.read(n) == zs.read(n) for n in zs.namelist()), z.namelist())
        r2 = m.layer_ranges_project([{"min_z": 1, "max_z": 3, "settings": {"perimeters": "4"}}], None, 1, r["file"], "t2")
        rg2 = m.parse_ranges_xml(zipfile.ZipFile(r2["file"]).read(m.RANGES_FILE).decode())
        check("ranges: second object added, first object's ranges and profile kept", r2["ok"] and set(rg2) == {1, 2}
              and rg2[2][0][2]["perimeters"] == "4" and zipfile.ZipFile(r2["file"]).read(m.HEIGHTS_FILE).decode() == prof, rg2)
        bad = m.layer_ranges_project([{"min_z": 3, "max_z": 5}, {"min_z": 1, "max_z": 2, "settings": {"temperature": "220"}},
                                      {"min_z": 6, "max_z": 7, "settings": {"layer_height": "0.02"}},
                                      {"min_z": 30, "max_z": 31}], None, 0, r["file"], "bad")
        errs = " | ".join(bad.get("errors", []))
        check("ranges: overlap, setting not allowed in a range, layer height limits, above the object refused",
              not bad["ok"] and "overlaps 2-4" in errs and "temperature: not allowed" in errs and "0.02 mm outside" in errs
              and "starts above the object" in errs and len(os.listdir(m.SLICE_DIR)) == 2, errs)
    finally:
        m.SLICE_DIR = old
    g = os.path.join(d, "h.gcode")
    open(g, "w").write("".join(f";LAYER_CHANGE\n;Z:{zz:g}\n;HEIGHT:{hh:g}\nG1 Z{zz:g}\n" for zz, hh in
                               ((0.2, 0.2), (2.0, 0.2), (2.1, 0.1), (2.2, 0.1), (4.0, 0.1), (4.2, 0.2))))
    seen = m.layer_heights_seen(g)
    chk = m.check_range_heights(seen, [(2.0, 4.0, {"layer_height": "0.1"}), (4.0, 6.0, {"layer_height": "0.15"})])
    check("ranges: layer heights per range read from the G-code", seen[2] == (2.1, 0.1) and chk[0]["ok"]
          and chk[0]["heights_used"] == [0.1] and not chk[1]["ok"], chk)


def edit_project_file(d, items=((0, 100, 100), (1, 150, 100))):
    """Synthetic project for the edit / model image tests: a 20 mm cube and a 'T' (overhang) block."""
    import os
    src = os.path.join(d, "proj.3mf")
    cfg = {"layer_height": "0.2", "min_layer_height": "0.07", "max_layer_height": "0.3", "nozzle_diameter": "0.4",
           "fill_density": "15%", "perimeters": "2", "temperature": "215", "support_material": "0", "seam_position": "aligned"}
    sq = [(0, 0), (20, 0), (20, 20), (0, 20)]
    slab = [tuple((x, y, z + 10) for x, y, z in t) for t in prism_tris(sq, 5.0)]
    stem = prism_tris([(8, 8), (12, 8), (12, 12), (8, 12)], 10.0)
    m.write_plate_3mf(src, [("cube", prism_tris(sq, 20.0)), ("tee", stem + slab)], list(items), cfg)
    return src


def offline_project_edit():
    """Painting + settings in a project copy: paint codec against strings built by hand from
    PrusaSlicer's serialize() rules (all split kinds, extended colour states), regions with known
    areas, existing paint kept, clear, objects with copies, per-object settings with and without an
    existing model config, everything else unchanged, bad requests leave no file."""
    import os, tempfile, zipfile, random
    import xml.etree.ElementTree as ET
    check("paint codec: leaves", [m.encode_paint(n) for n in (0, 1, 2)] == ["", "4", "8"] and m.decode_paint("4") == 1
          and m.decode_paint("") == 0)
    # Split on 3 sides, only child 0 painted: nibbles 3, child3=0, child2=0, child1=0, child0=4, read from the end.
    check("paint codec: 3-side split, children reversed", m.encode_paint((3, 0, [1, 0, 0, 0])) == "40003"
          and m.decode_paint("40003") == (3, 0, [1, 0, 0, 0]))
    check("paint codec: 1 / 2 side splits with special side", m.decode_paint("485") == (1, 1, [1, 2])
          and m.decode_paint("408A") == (2, 2, [1, 0, 2]), (m.decode_paint("485"), m.decode_paint("408A")))
    rnd = random.Random(1)

    def rnode(d_):
        """Random node, all split kinds and state sizes."""
        if d_ == 0 or rnd.random() < 0.4:
            return rnd.choice([0, 1, 2, 3, 16, 17, 200])
        s_ = rnd.randint(1, 3)
        return s_, 0 if s_ == 3 else rnd.randint(0, 2), [rnode(d_ - 1) for _ in range(s_ + 1)]
    nodes = [rnode(4) for _ in range(300)]
    check("paint codec: 300 random trees survive the round trip", all(m.decode_paint(m.encode_paint(n)) == n for n in nodes))
    tri = ((0, 0, 0), (8, 0, 0), (0, 6, 0))
    check("paint codec: children cover the parent exactly", all(
        abs(sum(m._area(t) for t in m.split_children(tri, s_, x)) - 24) < 1e-9 for s_ in (1, 2, 3) for x in (0, 1, 2)))
    try:
        m.decode_paint("3")
        check("paint codec: broken data refused", False)
    except ValueError:
        check("paint codec: broken data refused", True)
    d = tempfile.mkdtemp()
    src = edit_project_file(d)
    old, m.SLICE_DIR = m.SLICE_DIR, m.Path(d) / "slices"
    attr = lambda f, oid, a: [t.get(a, "") for t in m.object_mesh(m.project_model(f)[0], oid)[2]]
    try:
        r = m.project_edit([{"kind": "seam", "region": {"facing": "back"}}], source=src, name="a")
        check("edit: whole back face of the cube = 400 mm2, 2 triangles, unsplit", r["ok"] and r["painted"][0]["area_mm2"] == 400
              and sorted(x for x in attr(r["file"], "1", "slic3rpe:custom_seam") if x) == ["4", "4"], r)
        x = zipfile.ZipFile(r["file"]).read(m.MODEL_FILE).decode()
        check("edit: namespace + version metadata, XML valid", "xmlns:slic3rpe" in x and ET.fromstring(x) is not None
              and '<metadata name="slic3rpe:SeamPaintingVersion">1<' in x)
        zs, zd = zipfile.ZipFile(src), zipfile.ZipFile(r["file"])
        check("edit: other entries unchanged, source untouched", all(zs.read(n) == zd.read(n) for n in zs.namelist() if n != m.MODEL_FILE)
              and not any(attr(src, "1", "slic3rpe:custom_seam")))
        r2 = m.project_edit([{"kind": "seam", "region": {"facing": "back", "x": [109, 111]}},
                             {"kind": "seam", "mode": "block", "region": {"facing": "front"}}], source=src, name="b", resolution=0.5)
        a0 = r2["painted"][0]["area_mm2"]
        check("edit: 2 mm seam strip about 40 mm2 (split triangles), front blocked", r2["ok"] and abs(a0 - 40) < 6
              and r2["painted"][1]["area_mm2"] == 400, r2)
        r3 = m.project_edit([{"kind": "seam", "mode": "clear", "region": {"facing": "back"}},
                             {"kind": "supports", "region": {"all": True}}], source=r2["file"], name="c")
        got = attr(r3["file"], "1", "slic3rpe:custom_seam")
        check("edit: clear removes the strip, blocked front kept, other kind added",
              sorted(x for x in got if x) == ["8", "8"] and all(x == "4" for x in attr(r3["file"], "1", "slic3rpe:custom_supports")), got)
        r4 = m.project_edit([{"kind": "supports", "region": {"overhang": 45}}], object_index=1, source=src, name="d")
        check("edit: overhang = slab underside, bed contact not painted; hint that supports are off",
              r4["ok"] and abs(r4["painted"][0]["area_mm2"] - 400) < 0.1 and "supports are off" in r4["warnings"][0]
              and not any(attr(r4["file"], "1", "slic3rpe:custom_supports")), r4)
        r5 = m.project_edit(settings={"fill_density": "22%", "support_material": "on"},
                            object_settings={"perimeters": "4", "seam_position": "Rear"}, object_index=1, source=src, name="e")
        cfg, _ = m.read_config_file(r5["file"])
        ov = m.object_settings_3mf(r5["file"])["objects"]
        check("edit: project settings changed, others kept", cfg["fill_density"] == "22%" and cfg["support_material"] == "1"
              and cfg["perimeters"] == "2", r5)
        check("edit: per-object settings on that object only, whole mesh as one part", len(ov) == 1 and ov[0]["id"] == "2"
              and {k: v["value"] for k, v in ov[0]["overrides"].items()} == {"perimeters": "4", "seam_position": "rear"}
              and 'lastid="31"' in zipfile.ZipFile(r5["file"]).read(m.MODEL_CONFIG_FILE).decode(), ov)
        r6 = m.project_edit(object_settings={"perimeters": None, "fill_density": "40%"}, object_index=1, source=r5["file"], name="f")
        ov = m.object_settings_3mf(r6["file"])["objects"][0]["overrides"]
        check("edit: existing model config: one removed, one added, one kept", set(ov) == {"seam_position", "fill_density"}, ov)
        # PrusaSlicer's own files name objects only in the model config (found on a real project).
        nn = os.path.join(d, "noname.3mf")
        m.write_project_copy(r5["file"], nn, {m.MODEL_FILE: m.project_model(r5["file"])[0].replace(' name="tee"', "")})
        check("edit: object name from the model config", [o["name"] for o in m.project_model(nn)[1]] == ["cube", "tee"])
        n = len(os.listdir(m.SLICE_DIR))
        bad = m.project_edit([{"kind": "glue"}, {"kind": "seam", "mode": "on"}, {"kind": "seam", "region": {}},
                              {"kind": "seam", "region": {"z": [5, 1]}}, {"kind": "seam", "region": {"facing": "north"}},
                              {"kind": "seam", "region": {"radius": 3, "all": True}}],
                             {"no_such_key": "1", "fill_density": "lots"}, {"temperature": "220"}, 0, src, "bad")
        e = " | ".join(bad["errors"])
        check("edit: all bad requests named at once, nothing written", not bad["ok"] and len(bad["errors"]) == 9
              and "temperature: not a setting an object" in e and len(os.listdir(m.SLICE_DIR)) == n, e)
        miss = m.project_edit([{"kind": "seam", "region": {"x": [0, 5]}}], source=src, name="miss")
        check("edit: region beside the object refused with its box", not miss["ok"] and miss["object_box_mm"]["x"] == [100, 120]
              and len(os.listdir(m.SLICE_DIR)) == n, miss)
        cp = edit_project_file(tempfile.mkdtemp(), ((0, 100, 100), (0, 150, 100), (1, 100, 150)))
        r7 = m.project_edit([{"kind": "supports", "region": {"overhang": 45}}], object_index=1, source=cp, name="g")
        check("edit: index counts objects, not copies", r7["ok"] and r7["object"] == "tee", r7)
        r8 = m.layer_ranges_project([{"min_z": 1, "max_z": 2}], None, 1, cp, "h")
        check("ranges: index counts objects, not copies", r8["ok"] and r8["object"] == "tee" and r8["object_height_mm"] == 15, r8)
    finally:
        m.SLICE_DIR = old


def offline_model_image():
    """Model picture: the cube fills its silhouette, views differ, the depth buffer hides the back,
    painted faces get their colour only in the view that sees them, limits are checked."""
    import os, tempfile
    d = tempfile.mkdtemp()
    src = edit_project_file(d)
    old, m.SLICE_DIR = m.SLICE_DIR, m.Path(d) / "slices"
    oldl, m.LAYER_DIR = m.LAYER_DIR, m.Path(d) / "previews"
    try:
        f = m.project_edit([{"kind": "seam", "region": {"facing": "back"}}], source=src)["file"]
        tris, names = m.model_triangles(f, 0)

        def colours(view):
            """{(r, g, b): pixels} of one view."""
            w, h, b = m.render_model(tris, view, 200)
            return w, h, m.collections.Counter((b[i + 2], b[i + 1], b[i]) for i in range(0, len(b), 4))
        green = lambda c: sum(n for (r_, g, b_), n in c.items() if g > r_ * 2 and g > b_ * 1.5)
        w, h, back = colours("back")
        solid = w * h - back[m.LAYER_BG]
        check("model image: 20 mm cube from behind fills its square, all painted", names == ["cube"]
              and abs(solid - 176 * 176) < 400 and green(back) > 0.98 * solid, (w, h, solid, green(back)))
        check("model image: paint at the back is hidden from the front", green(colours("front")[2]) == 0
              and green(colours("iso_back")[2]) > 0)
        png, info = m.model_image(f, "iso_back", width=300)
        check("model image: PNG written, both objects, legend", png[:4] == b"\x89PNG" and info["objects"] == ["cube", "tee"]
              and os.path.exists(info["image"]) and list(info["paint_colours_rgb"]) == ["seam enforce"], info)
        for kw in ({"view": "below"}, {"object_index": 5}):
            try:
                m.model_image(f, **kw)
                check(f"model image: {kw} refused", False)
            except ValueError:
                check(f"model image: {kw} refused", True)
    finally:
        m.SLICE_DIR, m.LAYER_DIR = old, oldl


def tube_tris(ro, ri, h, n=48):
    """Closed mesh of a tube standing on Z = 0 (centre 30, 30)."""
    import math
    c = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
    p = lambda r_, k, z: (30 + r_ * c[k % n][0], 30 + r_ * c[k % n][1], z)
    out = []
    for k in range(n):
        for a, b, c_, d in ((p(ro, k, 0), p(ro, k + 1, 0), p(ro, k + 1, h), p(ro, k, h)),
                            (p(ri, k + 1, 0), p(ri, k, 0), p(ri, k, h), p(ri, k + 1, h)),
                            (p(ri, k, h), p(ro, k, h), p(ro, k + 1, h), p(ri, k + 1, h)),
                            (p(ri, k + 1, 0), p(ro, k + 1, 0), p(ro, k, 0), p(ri, k, 0))):
            out += [(a, b, c_), (a, c_, d)]
    return out


def sphere_tris(r_, n=24, c=(0.0, 0.0, 0.0)):
    """Closed UV sphere."""
    import math
    p = lambda i, j: (c[0] + r_ * math.sin(math.pi * i / n) * math.cos(2 * math.pi * (j % (2 * n)) / (2 * n)) * (0 < i < n),
                      c[1] + r_ * math.sin(math.pi * i / n) * math.sin(2 * math.pi * (j % (2 * n)) / (2 * n)) * (0 < i < n),
                      c[2] + r_ * math.cos(math.pi * i / n))
    out = []
    for i in range(n):
        for j in range(2 * n):
            a, b, c_, d = p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)
            out += ([(a, b, c_)] if i < n - 1 else []) + ([(a, c_, d)] if i > 0 else [])
    return [t for t in out if len(set(t)) == 3]


def offline_cut():
    """Mesh cutter: closed parts and exact volumes for a cube, a tube (ring-shaped and two-part cuts),
    a comb outline, a sphere and a hollow body, in all axes; cut through existing vertices; pin holes
    (count, volume, wall, none where it is too thin); split incl. a cavity; files, refusals."""
    import math, os, random, tempfile
    sq = [(0, 0), (20, 0), (20, 20), (0, 20)]
    cube = prism_tris(sq, 20.0)

    def good(tris, ax, pos, **kw):
        """Both parts closed, volumes add up (pin holes subtracted); returns (ok, info, stats)."""
        lo, up, i = m.cut_mesh(tris, ax, pos, **kw)
        a, b, w = m.mesh_stats(lo), m.mesh_stats(up), m.mesh_stats(tris)
        rad, dep = kw.get("pin_r", 1.6), kw.get("pin_depth", 5.0)
        hole = m.PIN_SIDES / 2 * math.sin(2 * math.pi / m.PIN_SIDES) * rad ** 2 * dep * 2 * i["pins"]
        return (a["watertight"] and b["watertight"] and abs(a["volume_mm3"] + b["volume_mm3"] + hole - w["volume_mm3"]) < 0.5
                and max(p[ax] for t in lo for p in t) <= pos + 0.01 and min(p[ax] for t in up for p in t) >= pos - 0.01), i, (a, b)
    ok, i, (a, b) = good(cube, 0, 5.0)
    check("cut: cube at x = 5 -> 2000 + 6000 mm3, 400 mm2 face", ok and a["volume_mm3"] == 2000 and b["volume_mm3"] == 6000 and i["cut_area_mm2"] == 400, (i, a, b))
    tube = tube_tris(20, 12, 30)
    r_ = [good(tube, 2, 11.0), good(tube, 0, 30.0), good(tube, 1, 14.0), good(tube, 0, 45.5)]
    check("cut: tube across (ring with hole), lengthwise through vertices (two faces), beside the bore", all(x[0] for x in r_), [x[1] for x in r_])
    ring = m.PIN_SIDES and 48 / 2 * math.sin(2 * math.pi / 48) * (400 - 144)
    check("cut: ring face has the exact area", abs(r_[0][1]["cut_area_mm2"] - ring) < 0.2, (r_[0][1], ring))
    comb = [(0, 0), (90, 0), (90, 30)] + [q for k in range(8, -1, -1) for q in ((k * 10 + 5, 30), (k * 10 + 5, 5), (k * 10, 5), (k * 10, 30))][:-2] + [(0, 5)]
    cen = [(x, y) for x, y in comb]
    tri = m.triangulate(cen, [])
    check("cut: comb outline triangulated exactly", abs(sum(abs(m._cross2(*(cen[q] for q in t))) for t in tri) / 2 - m._signed_area(cen)) < 1e-9
          and all(m._cross2(*(cen[q] for q in t)) >= 0 for t in tri) and len(tri) == len(cen) - 2, len(tri))
    rnd, bad = random.Random(3), 0
    for n in range(60):  # star outlines with holes, random and with many points
        k = rnd.randint(6, 60)
        out = [(w * math.cos(2 * math.pi * q / k), w * math.sin(2 * math.pi * q / k)) for q in range(k) for w in (rnd.uniform(14, 20),)]
        hs = [[(x + 1.5 * math.cos(-2 * math.pi * q / 9), y + 1.5 * math.sin(-2 * math.pi * q / 9)) for q in range(9)]
              for x, y in rnd.sample([(0, 0), (5, 0), (-5, 0), (0, 5), (0, -5), (5, 5), (-5, -5)], rnd.randint(0, 7))]
        pts = out + [q for h in hs for q in h]
        t = m.triangulate(out, hs)
        want = m._signed_area(out) + sum(m._signed_area(h) for h in hs)
        got = sum(m._cross2(*(pts[q] for q in x)) for x in t) / 2
        bad += abs(sum(abs(m._cross2(*(pts[q] for q in x))) for x in t) / 2 - want) > 1e-6 or abs(got - want) > 1e-6
    check("cut: 60 random outlines with up to 7 holes triangulated without overlap", bad == 0, bad)
    ball = sphere_tris(15)
    check("cut: sphere through its equator vertices and off-centre, every axis", all(good(ball, ax, p)[0] for ax in (0, 1, 2) for p in (0.0, 3.3, -7.123)))
    hollow = ball + [(c, b_, a_) for a_, b_, c in sphere_tris(9)]
    check("cut: hollow body keeps its cavity", good(hollow, 2, 1.0)[0] and good(hollow, 0, -12.0)[0])
    ok, i, _ = good(cube, 2, 10.0, pins=2, pin_r=1.6, pin_depth=5.0)
    check("cut: 2 pin holes in both halves, closed, volume exact", ok and i["pins"] == 2, i)
    ok, i, _ = good(tube, 2, 15.0, pins=3, pin_r=1.6, pin_depth=5.0)
    check("cut: 3 pins inside the 8 mm ring wall", ok and i["pins"] == 3, i)
    ok, i, _ = good(tube_tris(20, 17, 30), 2, 15.0, pins=2)
    check("cut: 3 mm wall is too thin for 3.2 mm holes -> none, still a clean cut", ok and i["pins"] == 0, i)
    ok, i, _ = good(cube, 2, 4.0, pins=1, pin_depth=5.0)
    check("cut: no pin that would break through the bottom", ok and i["pins"] == 0, i)
    two = cube + [tuple((x + 40, y, z) for x, y, z in t) for t in sphere_tris(5)] + \
        [(c, b_, a_) for a_, b_, c in (tuple((x + 40, y, z) for x, y, z in t) for t in sphere_tris(3))]
    sp = m.split_mesh(two)
    check("split: two bodies, biggest first, cavity stays inside its body", len(sp) == 2 and len(sp[0]) == len(cube)
          and len(sp[1]) == 2 * len(sphere_tris(5)), [len(x) for x in sp])
    d = tempfile.mkdtemp()
    old, m.MODEL_DIR = m.MODEL_DIR, m.Path(d) / "models"
    try:
        f = os.path.join(d, "bar.stl")
        m.write_stl(f, [tuple((x * 5 + 100, y, z) for x, y, z in t) for t in cube])
        r1 = m.model_cut(f, "x", parts=4, pins=2)
        check("cut: bar into 4 x 25 mm, 6 pins, STL files read back closed", r1["ok"] and [p["size_mm"][0] for p in r1["parts"]] == [25.0] * 4
              and r1["pins"]["needed"] == 6 and all(m.mesh_stats(m.read_stl(p["file"]))["watertight"] for p in r1["parts"])
              and m.mesh_stats(m.read_stl(r1["pin_file"]))["size_mm"] == [3.0, 3.0, 9.4], r1)
        r2 = m.model_cut(f, "x", ["30", "60,5"])
        check("cut: positions from the lower side, decimal comma", [p["size_mm"][0] for p in r2["parts"]] == [30.0, 30.5, 39.5], r2)
        opn = os.path.join(d, "open.stl")
        m.write_stl(opn, cube[:-1])
        n = len(os.listdir(m.MODEL_DIR))
        for label, fn in (("open mesh", lambda: m.model_cut(opn, "z", [5])), ("outside", lambda: m.model_cut(f, "z", [25])),
                          ("both", lambda: m.model_cut(f, "z", [5], 2)), ("axis", lambda: m.model_cut(f, "w", [5]))):
            try:
                fn()
                check(f"cut: refused ({label})", False)
            except ValueError:
                check(f"cut: refused ({label}), nothing written", len(os.listdir(m.MODEL_DIR)) == n)
        s3 = m.model_split(f)
        check("split: one connected body says so", not s3["ok"] and "model_cut" in s3["error"], s3)
    finally:
        m.MODEL_DIR = old


def offline_spools():
    """Spool tracking on a temporary spools.json: new spool, scale weight, one loaded spool, enough /
    not enough, booking with repeats, material mix-up, corrections, damaged file, preflight warning."""
    import os, tempfile
    d = tempfile.mkdtemp()
    old, m.SPOOL_FILE = m.SPOOL_FILE, m.Path(d) / "spools.json"
    g = os.path.join(d, "part.gcode")
    make_gcode(g, bridge=50.0)
    txt = open(g).read()
    open(g, "w").write(txt.replace("; prusaslicer_config = begin", "; total filament used [g] = 60.00\n; prusaslicer_config = begin"))
    mat = m.gcode_grams(g)[2] or "PLA"

    def refused(fn):
        """True if fn raises ValueError."""
        try:
            fn()
            return False
        except ValueError:
            return True
    try:
        check("spools: empty list, check without a loaded spool explains itself", m.spool_list()["count"] == 0 and refused(lambda: m.spool_check(g)))
        a = m.spool_save("Grey", material=mat, empty_spool_g=155, gross_g=455, loaded=True)
        b = m.spool_save("Red PETG", material="PETG", loaded=True)
        c = m.spool_save(spool="grey", loaded=True)
        check("spools: scale weight minus empty spool, only one loaded", a["spool"]["remaining_g"] == 300 and b["spool"]["remaining_g"] == 1000
              and c["spool"]["loaded"] and [s["name"] for s in m.spool_list()["spools"] if s.get("loaded")] == ["Grey"], (a, b, c))
        k = m.spool_check(g, prints=5)
        check("spools: 5 x 60 g do not fit 300 g with the reserve, 4 do", not k["enough"] and k["prints_possible"] == 4 and m.spool_check(g, prints=4)["enough"], k)
        dry = m.spool_use(file=g, prints=2, dry_run=True)
        u1, u2 = m.spool_use(file=g, prints=2), m.spool_use(file=g)
        check("spools: booking, dry run changes nothing, repeat is named", dry["after_g"] == 180 and u1["before_g"] == 300
              and u2["after_g"] == 120 and "2 time(s)" in u2["note"], (dry, u1, u2))
        check("spools: wrong material not booked", not m.spool_use("Red PETG", g)["ok"] and m.find_spool(m.load_spools(), "red")["remaining_g"] == 1000)
        fix = m.spool_save(spool="1", gross_g="250,5")
        check("spools: correction by scale is in the history", fix["spool"]["remaining_g"] == 95.5 and fix["spool"]["last_entry"]["what"] == "corrected", fix)
        over = m.spool_use(grams=200)
        check("spools: more than left -> 0 and a warning", over["after_g"] == 0 and "weigh" in over["warning"], over)
        check("spools: refused: duplicate name, impossible weight, unknown, ambiguous, gross without empty weight", all(map(refused, (
            lambda: m.spool_save("grey"), lambda: m.spool_save(spool="grey", remaining_g=5000), lambda: m.spool_check(g, "blue"),
            lambda: m.find_spool(m.load_spools(), "re"), lambda: m.spool_save(spool="red petg", gross_g=500)))))
        get, m.prusalink_get = m.prusalink_get, lambda p_: {"printer": {"state": "IDLE"}, "telemetry": {"material": mat}, "nozzle_diameter": 0.4}
        try:
            pf = m.preflight(g, run_risk=False)
        finally:
            m.prusalink_get = get
        sp = [x for x in pf["checks"] if x["check"] == "spool"]
        check("spools: preflight warns, never blocks", sp and sp[0]["status"] == "warn" and "not enough" in sp[0]["detail"]
              and not any(x.startswith("spool") for x in pf["blockers"]), sp)
        m.spool_save(spool="grey", archived=True)
        check("spools: archived spool hidden and unloaded", m.spool_list()["count"] == 1 and m.spool_list(include_archived=True)["count"] == 2)
        m.SPOOL_FILE.write_text("{broken")
        check("spools: damaged file is reported, not overwritten", refused(lambda: m.spool_save("New")) and m.SPOOL_FILE.read_text() == "{broken"
              and os.path.exists(str(m.SPOOL_FILE) + ".bak"))
    finally:
        m.SPOOL_FILE = old


def offline_filament_preset():
    """New filament presets in a synthetic PrusaSlicer folder: plan first, full copy + changes, parent
    of a system base, nothing overwritten, bad names / values refused, rejected file not written."""
    import os, tempfile
    d = tempfile.mkdtemp()
    for sub in ("vendor", "filament"):
        os.makedirs(os.path.join(d, sub))
    open(os.path.join(d, "vendor", "PrusaResearch.ini"), "w").write(
        "[vendor]\nname = Prusa Research\n\n[filament:*common*]\nfilament_diameter = 1.75\nfan_always_on = 1\nstart_filament_gcode = \"M900 K0\\nM1\"\n\n"
        "[filament:Prusament PLA @COREONE HF0.6]\ninherits = *common*\nfilament_type = PLA\ntemperature = 230\nfilament_max_volumetric_speed = 24\nrenamed_from = x\n")
    mine = os.path.join(d, "filament", "My ePLA.ini")
    open(mine, "w", encoding="utf-8").write("# generated by PrusaSlicer 2.9.7\ncompatible_printers = \nfilament_max_volumetric_speed = 15\n"
                                            "filament_notes = \"a\\nb\"\nfilament_type = PLA\ninherits = \ntemperature = 215\n")
    before = open(mine, "rb").read()
    val, m.validate_ini = m.validate_ini, lambda p, e=None, **k: {"ok": "temperature = 999" not in open(p, encoding="utf-8").read()}
    try:
        kw = dict(changes={"temperature": "225", "filament_max_volumetric_speed": "20,5"}, notes='Tested "24.12."\nok', base_dir=d)
        p = m.filament_preset_create("My ePLA HF0.6", "my epla", **kw)
        check("filament preset: only a plan without confirm", p["needs_confirmation"] and set(p["changes"]) == {"temperature", "filament_max_volumetric_speed"}
              and len(os.listdir(os.path.join(d, "filament"))) == 1, p)
        r_ = m.filament_preset_create("My ePLA HF0.6", "my epla", confirm=True, **kw)
        t = open(r_["file"], encoding="utf-8").read()
        check("filament preset: full copy with changes, notes escaped, base untouched", r_["ok"] and "\ntemperature = 225\n" in t
              and "filament_max_volumetric_speed = 20.5\n" in t and "compatible_printers = \n" in t
              and 'filament_notes = "Tested \\"24.12.\\"\\nok"\n' in t and open(mine, "rb").read() == before, t)
        s_ = m.filament_preset_create("Sys copy", "Prusament PLA @COREONE HF0.6", {"filament_colour": "#aabbcc"}, None, True, d)
        t = open(s_["file"], encoding="utf-8").read()
        check("filament preset: system base resolved with its parents, 'inherits' set", "inherits = Prusament PLA @COREONE HF0.6\n" in t
              and 'start_filament_gcode = "M900 K0\\nM1"\n' in t and "fan_always_on = 1" in t and "filament_colour = #AABBCC" in t and "renamed_from" not in t, t)
        bad = m.filament_preset_create("x", "My ePLA", {"fill_density": "20%", "temperature": "hot", "filament_colour": "red"}, None, True, d)
        rej = m.filament_preset_create("y", "My ePLA", {"temperature": "999"}, None, True, d)
        errs = 0
        for nm, base in (("my epla", "My ePLA"), ("a/b", "My ePLA"), ("Prusament PLA @COREONE HF0.6", "My ePLA"), ("z", "No such"), ("", "My ePLA")):
            try:
                m.filament_preset_create(nm, base, None, None, True, d)
            except ValueError:
                errs += 1
        check("filament preset: existing / invalid names, unknown base, bad values, CLI rejection: nothing written", len(bad["errors"]) == 3
              and not rej["ok"] and errs == 5 and sorted(os.listdir(os.path.join(d, "filament"))) == ["My ePLA HF0.6.ini", "My ePLA.ini", "Sys copy.ini"], (bad, rej, errs))
    finally:
        m.validate_ini = val


class FakeSlicer(m.Slicer):
    """Slicer without a window: values in a dict, one checkbox that reacts late (as on 2026-12-23:
    the click was reported as failed, and took effect only after the restore had read 'off')."""

    def __init__(self, vals, late_key=None, late_reads=3, stuck=()):
        """late_reads = how many readings still show the old state after a click; stuck = never writable."""
        self.vals, self.late_key, self.late_reads, self.stuck, self.queue, self.sliced = dict(vals), late_key, late_reads, stuck, [], []
        self._mode_was, self.index = None, {"keys": {}, "pages": {}}

    def get(self, key, tab=None):
        """Current value; pending late writes come true after late_reads readings."""
        for q in list(self.queue):
            q[2] -= 1
            if q[2] < 0:
                self.vals[q[0]] = q[1]
                self.queue.remove(q)
        return {"key": key, "value": self.vals[key], "type": "check" if self.vals[key] in ("on", "off") else "edit", "enabled": True}

    def set(self, key, value, tab=None, dry_run=False):
        """Write with read-back like the real one; the late key toggles later."""
        g = self.get(key)
        if self._matches(g["type"], g["value"], value):
            return {"key": key, "ok": True, "note": "already set"}
        if key in self.stuck and value != self.stuck[key]:
            return {"key": key, "ok": False, "after": g["value"]}
        if key == self.late_key:
            self.queue.append([key, value, self.late_reads])
            return {"key": key, "ok": False, "before": g["value"], "after": g["value"]}
        self.vals[key] = str(value)
        return {"key": key, "ok": True}

    def slice(self, wait_s=300):
        """Remember what would have been sliced."""
        self.sliced.append(dict(self.vals))
        return {"ok": True, "time": {"normal": {"text": "1m", "seconds": 60}}, "filament_g": 1.0, "cost": 0.1}

    def status(self):
        """Only the flag compare_variants needs."""
        return {"modified": True}


def offline_restore():
    """compare_variants gives back exactly the original values, also when a checkbox reacts late, and
    says so loudly when it cannot."""
    pause, m.RESTORE_PAUSE_S = m.RESTORE_PAUSE_S, 0
    start = {"ironing": "off", "fill_density": "15%", "perimeters": "2"}
    try:
        for reads in (0, 1, 2, 3, 4):
            f = FakeSlicer(start, "ironing", reads)
            r_ = f.compare_variants({"a": {"fill_density": "20%"}, "iron": {"ironing": "on", "fill_density": "30%"}})
            for _ in range(6):
                f.get("ironing")  # anything still pending would show up now
            check(f"restore: late checkbox ({reads} readings) ends as it was", r_["restored"] and f.vals == start and not f.queue, (r_, f.vals))
        f = FakeSlicer(start)
        r_ = f.compare_variants({"a": {"fill_density": "20%"}, "b": {"perimeters": "4"}})
        check("restore: normal run, each variant from the original values", r_["ok"] and f.vals == start
              and [x["perimeters"] + x["fill_density"] for x in f.sliced] == ["215%", "220%", "415%"], f.sliced)
        f = FakeSlicer(start, stuck={"fill_density": "20%"})
        r_ = f.compare_variants({"a": {"fill_density": "20%", "perimeters": "3"}})
        check("restore: a value that cannot be set back is named, the others are restored", not r_["restored"] and not r_["ok"]
              and r_["not_restored"] == {"fill_density": {"is": "20%", "should_be": "15%"}} and "NOT RESTORED" in r_["warning"]
              and f.vals["perimeters"] == "2", r_)
    finally:
        m.RESTORE_PAUSE_S = pause


def offline_calibration():
    """Calibration towers: closed meshes, heights; speeds / temperatures written per step into a
    synthetic sliced file and measured again; other lines untouched; reading a result; refusals."""
    import json, math, os, tempfile
    mesh, top = m.flow_tower(9, 6)
    st = m.mesh_stats(mesh)
    check("calibration: flow tower closed, 111.2 x 41.2 x 58 mm", st["watertight"] and top == 58 and st["size_mm"] == [111.2, 41.2, 58.0], st)
    mesh, top = m.temperature_tower(8, 8)
    check("calibration: temperature tower from closed bodies, 68 mm", top == 68 and all(m.mesh_stats(b)["watertight"] for b in m.split_mesh(mesh))
          and m.mesh_stats(mesh)["size_mm"][2] == 68, m.mesh_stats(mesh))
    v = [m.mesh_stats(m.ironing_tile(i)) for i in range(1, 10)]
    check("calibration: tiles 1-9 closed, one notch less volume each", all(x["watertight"] for x in v)
          and all(abs(a["volume_mm3"] - b["volume_mm3"] - 1.2 * 1.2 * 3) < 0.11 for a, b in zip(v, v[1:])), [x["volume_mm3"] for x in v])
    d = tempfile.mkdtemp()
    src, area = os.path.join(d, "raw.gcode"), math.pi * (1.75 / 2) ** 2
    lines = ["M83", "G90", "M104 S215", "G1 F1200"]
    for n in range(1, 41):  # 0.4 mm layers up to 16 mm; wall cross-section 0.16 mm2
        lines += [";LAYER_CHANGE", f";Z:{n * 0.4:.1f}", ";HEIGHT:0.4", f"G1 Z{n * 0.4:.1f} F9000", ";TYPE:External perimeter", "G1 F3000",
                  f"G1 X{100 if n % 2 else 0} Y0 E{100 * 0.16 / area:.5f}", "G1 E-.7 F2700", ";TYPE:Solid infill", "G1 F4800", "G1 Y1 E.05", "G1 Y0 F18000"]
    open(src, "w").write("\n".join(lines) + "\n")
    bands = [(4, 8, 10.0), (8, 12, 20.0), (12, 16, 30.0)]
    dst = os.path.join(d, "flow.gcode")
    m.rewrite_steps(src, dst, bands, "max_flow", area)
    got = m.measure_steps(dst, bands, "max_flow", area)
    a, b = open(src).read().splitlines(), open(dst).read().splitlines()
    ch = [(x, y) for x, y in zip(a, b) if x != y]
    check("calibration: flow steps 10 / 20 / 30 mm3/s in the file, speed = flow / cross-section", [round(g[0], 1) for g in got] == [10, 20, 30]
          and [round(g[1], 1) for g in got] == [62.5, 125, 187.5], got)
    check("calibration: only the wall speed lines changed", len(a) == len(b) and len(ch) == 30 and {x for x, _ in ch} == {"G1 F3000"}, ch[:3])
    dst2 = os.path.join(d, "temp.gcode")
    m.rewrite_steps(src, dst2, [(4, 8, 230.0), (8, 12, 225.0), (12, 16, 220.0)], "temperature", area)
    t = [ln for ln in open(dst2) if ln.startswith("M104")]
    check("calibration: one M104 per temperature step", [x.split()[1] for x in t] == ["S215", "S230", "S225", "S220"]
          and [g[0] for g in m.measure_steps(dst2, [(4, 8, 0), (8, 12, 0), (12, 16, 0)], "temperature", area)] == [230, 225, 220], t)
    mesh, top = m.pressure_tower(13, 5)
    st = m.mesh_stats(mesh)
    check("calibration: pressure advance tower closed, 90.8 x 50.8 x 69 mm", st["watertight"] and top == 69 and st["size_mm"] == [90.8, 50.8, 69.0], st)
    pa, raw = [(4, 8, 0.0), (8, 12, 0.005), (12, 16, 0.0125)], open(src).read()
    for name, end, want in (("own value set again", "", "M572 S0.032"), ("reset of the end G-code kept", "M572 S0 ; off\n", "M572 S0")):
        s2, d2 = os.path.join(d, name[:3] + "_raw.gcode"), os.path.join(d, name[:3] + ".gcode")
        open(s2, "w").write("M572 S0.032\n" + raw + end + "; filament used [mm] = 1\n")
        m.rewrite_steps(s2, d2, pa, "pressure_advance", area)
        t = [" ".join(x.split(";")[0].split()) for x in open(d2) if x.startswith("M572")]
        check(f"calibration: one M572 per pressure advance step, {name}", t == ["M572 S0.032", "M572 S0", "M572 S0.005", "M572 S0.0125", want]
              and [g[0] for g in m.measure_steps(d2, pa, "pressure_advance", area)] == [0, 0.005, 0.0125], t)
    ln = open(d2).read().split("\n")
    k = next(i for i, x in enumerate(ln) if x == ";Z:10.0")
    open(d2, "w").write("\n".join(ln[:k + 2] + ["M572 S0.09"] + ln[k + 2:]))
    check("calibration: a foreign M572 inside a step is found by the self-check", m.measure_steps(d2, pa, "pressure_advance", area)[1][0] is None)
    open(d2 + ".json", "w").write(json.dumps({"kind": "pressure_advance", "filament": "x", "nozzle_mm": 0.6, "test_temperature": 225,
                                              "steps": [{"value": v_, "z_from": 4 + 5 * i, "z_to": 9 + 5 * i} for i, v_ in enumerate((0.02, 0.025, 0.03))]}))
    q = [m.calibration_read(d2, z) for z in (6, 10, 19)]
    check("calibration: pressure advance read, finer / higher next test", [x["pressure_advance"] for x in q] == [0.02, 0.025, 0.03]
          and q[1]["next_test"] == {"start": 0.02, "end": 0.03, "step": 0.001} and q[2]["next_test"]["start"] == 0.03
          and q[1]["start_filament_gcode"] == "M572 S0.025" and q[1]["settings"] == {}, q)
    js = {"kind": "max_flow", "filament": "x", "nozzle_mm": 0.6, "test_temperature": 225,
          "steps": [{"value": val, "z_from": lo, "z_to": hi} for lo, hi, val in bands]}
    open(dst + ".json", "w").write(json.dumps(js))
    q = [m.calibration_read(dst, z) for z in (13, 12, None, "9,5")]
    check("calibration: bad from 13 mm -> 20 is good, 17.5 recommended; all good -> limit is higher; bad at 9.5 -> 10",
          [x["last_good_mm3_s"] for x in q] == [20, 20, 30, 10] and q[0]["settings"] == {"filament_max_volumetric_speed": "17.5"}
          and "no limit found" in q[2]["note"], q)
    check("calibration: first step already bad", not m.calibration_read(dst, 5)["ok"])
    bad = 0
    for fn in (lambda: m.calibration_read(dst, 99), lambda: m._steps(15, 15, 1, "x"), lambda: m._steps(0, 100, 1, "x"),
               lambda: m.calibration_build("colour"), lambda: m.calibration_read(os.path.join(d, "none.gcode"))):
        try:
            fn()
        except (ValueError, FileNotFoundError):
            bad += 1
    check("calibration: impossible requests refused", bad == 5, bad)


def offline_pressure_lines():
    """Line test: frame mesh, block between the last layer and the end G-code, measured again, wrong
    values found, digits complete, reading by the printed number."""
    import json, math, os, tempfile
    d, area = tempfile.mkdtemp(), math.pi * (1.75 / 2) ** 2
    st = m.mesh_stats(m.frame(107, 90, 1.8, 0.2))
    check("pressure lines: frame closed, right size and volume", st["watertight"] and st["size_mm"] == [107.0, 90.0, 0.2] and abs(st["volume_mm3"] - 139.2) < 0.2, st)
    vals = [0.01, 0.018, 0.105]
    block, rows = m.pressure_lines(vals, 125, 110, 0.2, 0.1274, 0.053, 125, 2500, 0.7, (200, 40, 25))
    src, dst = os.path.join(d, "raw.gcode"), os.path.join(d, "x.gcode")
    head = ["G90", "M83", "M572 S0.019 ; PA", ";LAYER_CHANGE", ";Z:0.2", ";TYPE:Perimeter", "G1 X80 Y80 F6000", "G1 X160 Y80 E4.24 F2700", "G1 E-.7 F2400"]
    for name, end, want in (("end G-code resets", [";TYPE:Custom", "M104 S0", "M572 S0 ; reset"], "M572 S0"), ("own value set again", [";TYPE:Custom", "M104 S0"], "M572 S0.019")):
        open(src, "w").write("\n".join(head + end) + "\n")
        m.insert_lines(src, dst, block)
        t = open(dst).read().splitlines()
        got = m.measure_lines(dst, rows, area)
        pa = [ln.split(" ;")[0] for ln in t if ln.startswith("M572")]
        check(f"pressure lines: values, speeds and amount measured, {name}", [g[0] for g in got] == vals and pa[-1] == want
              and all([p[:2] for p in g[1]] == [(20, 20), (40, 125), (20, 20)] and abs(p[2] - 0.1275) < 0.001 for g in got for p in g[1])
              and t[:9] == head and t.index("M104 S0") > t.index("M572 S0.105 ; SliceMate line 105"), (got, pa))
    e = [x for x in t if x.startswith("G1 E")]
    check("pressure lines: every stroke starts and ends retracted", len(e) % 2 == 1 and all(a == "G1 E0.7 F1500" and b == "G1 E-0.7 F2400" for a, b in zip(e[1::2], e[2::2])), e[:5])
    open(dst, "w").write("\n".join(t).replace("M572 S0.018 ; SliceMate line 18", "M572 S0.02").replace("E2.12000 F7500", "E1.9 F7500", 1))
    bad = m.measure_lines(dst, rows, area)
    check("pressure lines: wrong value or amount is noticed", bad[1][0] == 0.02 and bad[0][1][1][2] < 0.12, bad)
    check("pressure lines: all digits inside their box", set(m.CALIB_DIGITS) == set("0123456789") and all(0 <= c <= 1 for g in m.CALIB_DIGITS.values() for ln in g for p in ln for c in p))
    open(dst + ".json", "w").write(json.dumps({"kind": "pressure_lines", "filament": "x", "nozzle_mm": 0.6, "steps": [{"value": v, "tile": round(v * 1000)} for v in vals]}))
    q, r_ = m.calibration_read(dst, tile=18), m.calibration_read(dst, tile=105)
    try:
        m.calibration_read(dst, z=12)
        no = False
    except ValueError:
        no = True
    check("pressure lines: read by the printed number, last line -> repeat with higher values", q["pressure_advance"] == 0.018 and r_.get("repeat") and no
          and m.CALIB_KIND["pressure_advance"] in m.CALIB_READ, (q, r_))


def offline_flow_tiles():
    """Flow tiles: only the extruded amount of the tiles changes, from the second layer on; measured again."""
    import os, tempfile
    d = tempfile.mkdtemp()
    src, dst = os.path.join(d, "a.gcode"), os.path.join(d, "b.gcode")
    lines = ["G90", "M83", "G1 X5 Y5 F3000", "G1 X200 E9 ; purge"]
    for n in (1, 2, 3):
        lines += [";LAYER_CHANGE", f";Z:{n * 0.2:.1f}", ";TYPE:Solid infill"]
        for x in (10, 50):
            lines += [f"G1 X{x} Y10 F9000", "G1 E.7 F2400", f"G1 X{x + 20} Y10 E1.5 F3000 ; E9", f"G3 X{x + 20} Y20 I0 J5 E.5", f"G1 X{x} Y20 E-.2", "G1 E-.5 F2400"]
        lines += ["G1 X100 Y100 F9000", "G1 X120 Y100 E1"]
    open(src, "w").write("\n".join(lines) + "\n")
    boxes = [(9, 9, 31, 31), (49, 9, 71, 31)]
    m.scale_tiles(src, dst, boxes, [0.94, 1.02])
    a, b = open(src).read().splitlines(), open(dst).read().splitlines()
    ch = [(x, y) for x, y in zip(a, b) if x != y]
    got = [m.measure_tiles(f, boxes) for f in (src, dst)]
    check("flow tiles: amount scaled per tile, first layer the same", [[round(v, 4) for v in t] for t in got[1]] == [[2.0, 3.76], [2.0, 4.08]]
          and got[0] == [[2.0, 4.0], [2.0, 4.0]], got)
    check("flow tiles: only extruding moves inside the tiles change", len(a) == len(b) and len(ch) == 8
          and set(ch) == {("G1 X30 Y10 E1.5 F3000 ; E9", "G1 X30 Y10 E1.41000 F3000 ; E9"), ("G3 X30 Y20 I0 J5 E.5", "G3 X30 Y20 I0 J5 E0.47000"),
                          ("G1 X70 Y10 E1.5 F3000 ; E9", "G1 X70 Y10 E1.53000 F3000 ; E9"), ("G3 X70 Y20 I0 J5 E.5", "G3 X70 Y20 I0 J5 E0.51000")}, ch)


def offline_retraction_shrinkage():
    """Retraction sections: only the retractions change, wipe parts included, start and end G-code stay. Shrinkage:
    closed bodies, the maths from caliper values, wrong input. Reading and problem mode."""
    import json, tempfile
    d = m.Path(tempfile.mkdtemp())
    src, dst = d / "a.gcode", d / "b.gcode"
    layer = lambda z: [f";Z:{z:g}", ";TYPE:External perimeter", "G1 X20 Y0 E1.5", "G1 E-.56 F2400", ";WIPE_START", "G1 X19 Y0 E-.1", "G2 X18 Y1 I0 J1 E-.04",
                       ";WIPE_END", "G1 X50 Y0 F9000", "G1 E.72 F2400", "G1 X70 Y0 E1.5 ; E-9"]
    src.write_text("\n".join(["M83", "G1 E-2 F2400", "G1 E2 F2400", *layer(3), *layer(5), *layer(9), "G1 E-.7 F2400", ";TYPE:Custom", "G1 E-3 F2400"]))
    bands = [(4, 8, 0.5), (8, 12, 1.4)]
    m.set_retractions(src, dst, bands)
    a, b = src.read_text().split("\n"), dst.read_text().split("\n")
    ch = [(x, y) for x, y in zip(a, b) if x != y]
    check("retraction: every section gets its length, wipe included", m.measure_retractions(src, bands) == [(0.7, 1), (0.7, 2)]
          and m.measure_retractions(dst, bands) == [(0.5, 1), (1.4, 2)], m.measure_retractions(dst, bands))
    check("retraction: only retractions change, extra amount kept, start / foot / end untouched", len(ch) == 9 and b[:14] == a[:14] and b[-1] == a[-1]
          and ("G1 E.72 F2400", "G1 E0.52000 F2400") in ch and ("G2 X18 Y1 I0 J1 E-.04", "G2 X18 Y1 I0 J1 E-0.08000") in ch, ch)
    for nm, tris in (("posts", m.retraction_posts(7, 4)[0]), ("L with tall post", m.shrinkage_part()[0]), ("flat L", m.shrinkage_part(140, 0)[0])):
        edges = {}
        for t in tris:
            q = [tuple(round(v, 5) for v in p) for p in t]
            for i in range(3):
                e = (q[i], q[(i + 1) % 3])
                edges[e] = edges.get(e, 0) + 1
        check(f"calibration mesh: {nm} is closed, no edge used twice", all(n == 1 and edges.get(e[::-1]) == 1 for e, n in edges.items()))
    rows, st, notes = m.shrinkage_from([139.95, 20.12, 139.87, 20.14, 119.82, 19.97, 19.97, 14.97, 14.955], 140, 120)  # real part, 2026-12-25
    check("shrinkage: block that does not fit is replaced by the post, XY not proven, Z is", st == {"filament_shrinkage_compensation_xy": "0%",
          "filament_shrinkage_compensation_z": "0.15%"} and rows[0]["shrinkage_pct"] == 0.04 and len(notes) == 2, (rows, st, notes))
    rows, st, notes = m.shrinkage_from(["139,60", 19.97, 139.62, 19.96], 140, 0)
    check("shrinkage: four values without the tall post, decimal comma", st == {"filament_shrinkage_compensation_xy": "0.3%"} and not notes, (rows, st))
    st = m.shrinkage_from([140.1, 20, 140.1, 20, 120.1, 20.0], 140, 120)[1]
    check("shrinkage: part larger than the model = no compensation", set(st.values()) == {"0%"}, st)
    bad = 0
    for v, tall in (([139.9, 20], 120), ([20, 139.9, 139.9, 20], 0), ([139.9, 20, 139.9, 20], 120)):
        try:
            m.shrinkage_from(v, 140, tall)
        except ValueError:
            bad += 1
    check("shrinkage: missing values and wrong order refused", bad == 3, bad)
    en, de = m.gui_language_problem(["File", "Edit", "Window", "View", "Configuration", "Help"]), m.gui_language_problem(["Datei", "Bearbeiten", "Fenster", "Anzeige", "Konfiguration", "Hilfe"])
    check("language: English menu bar accepted, no menu bar = no verdict, German named with the way to change it",
          en is None and m.gui_language_problem([]) is None and "Datei" in de and "Language" in de and "English" in de, (en, de))
    plan = [m.measuring_plan({"kind": "shrinkage", "arm_mm": a, "tall_mm": t}) for a, t in ((140, 120), (180, 150), (140, 0))]
    check("shrinkage: measuring plan is there, other sizes are pointed out", all(m.Path(p["measuring_plan"]).read_bytes()[:4] == b"%PDF" for p in plan)
          and "measuring_plan_note" not in plan[0] and "180 mm" in plan[1]["measuring_plan_note"] and "5 to 7" in plan[2]["measuring_plan_note"]
          and m.measuring_plan({"kind": "retraction"}) == {}, plan)
    f = d / "r.gcode"
    m.Path(str(f) + ".json").write_text(json.dumps({"kind": "retraction", "filament": "T", "nozzle_mm": 0.6, "current_retraction": 0.7,
        "steps": [{"tile": i + 1, "value": round(0.5 + 0.2 * i, 1), "z_from": 4 + 4 * i, "z_to": 8 + 4 * i} for i in range(7)]}))
    one, by_z, none = m.calibration_read(f, tile=3), m.calibration_read(f, z=15), m.calibration_read(f, tile=0)
    check("retraction: read by section or height; 0 = not the reason", one["settings"] == by_z["settings"] == {"filament_retract_length": "0.9"}
          and none["ok"] and none["settings"] == {} and "Dry" in none["note"], (one, by_z, none))
    got = {w: [t["test"] for t in m.diagnose_defect(w).get("tests", [])][:1] for w in ("I have hairs", "f\u00e4den", "corners bulge", "does not fit", "ringing")}
    check("problem mode: a defect names the test that helps", got == {"I have hairs": ["retraction"], "f\u00e4den": ["retraction"], "corners bulge": ["pressure_advance"],
          "does not fit": ["flow"], "ringing": []}, got)
    check("problem mode: every named test exists", all(k in m.DEFECTS and t in m.CALIB_LEVELS for k, ts in m.PROBLEM_TESTS.items() for t, _ in ts))


def offline_calib_session():
    """Calibration session: order, results carried into later tests, resume from the file, outdated
    steps, repeated / finer pressure advance test, skipping, restart (tests are simulated, no slicing)."""
    import json, tempfile
    d = m.Path(tempfile.mkdtemp())
    old, calls = (m.CALIB_DIR, m.calibration_build, m.CALIB_KIND), []
    m.CALIB_DIR, m.CALIB_KIND = d / "calibration", {"pressure_advance_fine": "pressure_advance", "flow": "flow_tiles", "flow_fine": "flow_tiles"}  # tower readings (heights) for every step
    cfg = d / "base.ini"
    cfg.write_text('filament_settings_id = "Test PLA"\nnozzle_diameter = 0.6\nnozzle_high_flow = 1\ntemperature = 215\n'
                   'filament_max_volumetric_speed = 24\nextrusion_multiplier = 1\nstart_filament_gcode = "{if nozzle_diameter[0]==0.4}M572 S0.036{else}M572 S0.02{endif}"\n')

    def fake(kind, start=None, end=None, step=None, config=None, found=None, **kw):
        calls.append((kind, dict(found or {}), start, end, step))
        f = m.CALIB_DIR / f"{kind}_{len(calls)}.gcode"
        if kind == "flow_tiles":
            now = (found or {}).get("extrusion_multiplier", 1)
            steps = [{"tile": i, "value": v, "extrusion_multiplier": round(now * (1 + v / 100), 4)} for i, v in enumerate(m._steps(start or -6, end or 6, step or 2, kind), 1)]
            m.Path(str(f) + ".json").write_text(json.dumps({"kind": kind, "filament": "Test PLA", "nozzle_mm": 0.6, "steps": steps}))
            return {"ok": True, "file": str(f)}
        vals = {"temperature": [230, 225, 220, 215], "max_flow": [15, 20, 25, 30], "ironing": []}.get(kind)
        vals = m._steps(start or 0, end or 0.06, step or 0.005, kind) if vals is None else vals
        steps = [{"value": v, "z_from": 4 + 5 * i, "z_to": 9 + 5 * i} for i, v in enumerate(vals)] or \
            [{"tile": i, "ironing_speed": 30 * i, "ironing_flowrate": 10} for i in (1, 2)]
        m.Path(str(f) + ".json").write_text(json.dumps({"kind": kind, "filament": "Test PLA", "nozzle_mm": 0.6, "steps": steps}))
        return {"ok": True, "file": str(f)}
    try:
        m.calibration_build = fake
        s = m.calib_session_start("thorough", str(cfg))
        cfg.unlink()  # the session has its own copy of the settings
        check("calib session: file per filament and nozzle, own settings copy, old values", m.calib_session_file("Test PLA", 0.6, True).exists()
              and s["config"] != str(cfg) and m.read_config_file(s["config"])[0]["temperature"] == "215"
              and s["before"] == {"temperature": "215", "filament_max_volumetric_speed": "24", "extrusion_multiplier": "1", "pressure_advance": 0.02}, s)
        check("calib session: nothing to read yet", not m.calib_session_read(s, 10)["ok"] and m.calib_next(s) == "temperature")
        m.calib_session_build(s)
        q = m.calib_session_read(s, 12)
        s = m.calib_sessions()[0]  # as after a restart of the server
        m.calib_session_build(s)
        q2 = m.calib_session_read(s, 20)
        check("calib session: temperature, then max flow with it, after reloading the file", q["next"] == "max_flow" and q2["next"] == "pressure_advance"
              and calls[1][:2] == ("max_flow", {"temperature": 225.0}) and m.calib_found(s) == {"temperature": 225.0, "filament_max_volumetric_speed": 22.0}, (calls, m.calib_found(s)))
        m.calib_session_build(s)
        q = m.calib_session_read(s, 69)
        m.calib_session_build(s)
        check("calib session: best value at the end of the range -> higher test, nothing stored", q["stored"] is False and calls[3][2:] == (0.06, 0.1, 0.005)
              and m.calib_next(s) == "pressure_advance", (q, calls[-1]))
        m.calib_session_build(s, start=0, end=0.06, step=0.005)
        q = m.calib_session_read(s, 31)
        m.calib_session_build(s)
        q2 = m.calib_session_read(s, 20)
        check("calib session: finer test around the first value, its result counts", q["next"] == "pressure_advance_fine" and calls[-1][2:] == (0.02, 0.03, 0.001)
              and calls[-1][1]["pressure_advance"] == 0.025 and m.calib_found(s)["pressure_advance"] == 0.023, (calls[-1], m.calib_found(s)))
        m.calib_session_build(s)
        q = m.calib_session_read(s, tile=7)
        m.calib_session_build(s)
        check("calib session: best flow tile at the end of the range -> next test goes on there", q["stored"] is False and calls[-1][2:] == (6, 18, 2), (q, calls[-1]))
        m.calib_session_build(s, start=-6, end=6, step=2)
        q = m.calib_session_read(s, tile=2)
        m.calib_session_build(s)
        q2 = m.calib_session_read(s, tile=5)
        check("calib session: flow, then fine tiles around it; the last multiplier counts", q["next"] == "flow_fine" and "check pressure advance" in q["note"]
              and calls[-1][1]["extrusion_multiplier"] == 0.96 and calls[-1][2:] == (-1.5, 1.5, 0.5) and m.calib_found(s)["extrusion_multiplier"] == 0.9648, (q, q2, calls[-1]))
        m.calib_session_build(s)
        q = m.calib_session_read(s, tile=2)
        check("calib session: complete", q["next"] is None and calls[-1][1]["pressure_advance"] == 0.023 and not m.calib_session_build(s)["ok"], m.calib_steps(s))
        m.calib_session_build(s, "temperature")
        same = m.calib_session_read(s, 12, test="temperature")
        m.calib_session_build(s, "temperature")
        q = m.calib_session_read(s, 17, test="temperature")
        check("calib session: new temperature makes the later results outdated, the same one does not", same["outdated"] == []
              and q["outdated"] == ["max_flow", "pressure_advance", "pressure_advance_fine", "flow", "flow_fine", "ironing"] and m.calib_found(s) == {"temperature": 220.0}
              and q["next"] == "max_flow", (same, q))
        m.calib_session_skip(s)
        q = m.calib_session_skip(s)
        check("calib session: skipping pressure advance skips the finer test too", q["next"] == "flow", m.calib_steps(s))
        q = m.calib_session_skip(s)
        check("calib session: skipping flow skips the finer tiles too", q["next"] == "ironing", m.calib_steps(s))
        again = m.calib_session_start("standard", s["config"])
        new = m.calib_session_start("standard", s["config"], restart=True)
        check("calib session: continued with another level; restart keeps the old file", again["results"] and m.calib_next(again) is None
              and new["results"] == {} and len(list((m.CALIB_DIR / "sessions").glob("*.old"))) == 1 and len(m.calib_sessions()) == 1, again)
        g = d / "x.gcode"
        for top, want in (("M572 S0.02\n", ["M572 S0.03"]), ("", ["M572 S0.03", "M572 S0"])):
            g.write_text("G28\n" + top + ";LAYER_CHANGE\n;Z:0.2\nG1 X1 E1\n; filament used [mm] = 1\n")
            m.set_pressure_advance(g, 0.03)
            got = [ln.split(" ;")[0] for ln in g.read_text().splitlines() if ln.startswith("M572")]
            check(f"calib session: pressure advance result printed with, file {'with' if top else 'without'} own M572",
                  got == want and m.active_pressure_advance(g, {}) == 0.03, got)
        bad = 0
        for fn in (lambda: m.calib_session_start("fast", new["config"]), lambda: m.calib_session_build(new, "colour"), lambda: m.calib_session_skip(new, "ironing")):
            try:
                fn()
            except ValueError:
                bad += 1
        m.calib_session_file("Test PLA", 0.6, True).write_text("{broken")
        try:
            m.calib_sessions()
        except ValueError as e:
            bad += "damaged" in str(e)
        check("calib session: wrong names refused, damaged file reported", bad == 4, bad)
    finally:
        m.CALIB_DIR, m.calibration_build, m.CALIB_KIND = old


def offline_calib_extras():
    """v2.6.5: first layer test (amount only in layer 1, reading -> Z offset), PATuner results (simulated web
    page: mean / lowest, stored in the session, only reading paths, only this PC), report, same filament in
    another colour (results taken over, re-checked, outdated when the temperature differs), a test built outside the
    session entered with file=."""
    import json, os, tempfile
    d = m.Path(tempfile.mkdtemp())
    src, dst = str(d / "a.gcode"), str(d / "b.gcode")
    lines = ["G90", "M83", "G1 X5 Y5 F3000", "G1 X200 E9 ; purge"]
    for n in (1, 2):
        lines += [";LAYER_CHANGE", f";Z:{n * 0.2:.1f}", ";TYPE:Solid infill"]
        for x in (10, 50):
            lines += [f"G1 X{x} Y10 F9000", "G1 E.7 F2400", f"G1 X{x + 20} Y10 E1.5 F3000", f"G1 X{x} Y20 E.5", "G1 E-.5 F2400"]
    open(src, "w").write("\n".join(lines) + "\n")
    boxes = [(9, 9, 31, 31), (49, 9, 71, 31)]
    m.scale_tiles(src, dst, boxes, [0.9, 1.1], first_layer=True)
    got = [[round(v, 4) for v in t] for t in m.measure_tiles(dst, boxes)]
    z = [ln for ln in open(dst).read().splitlines() if ln.startswith(";Z:") or " Z" in ln]
    check("first layer: amount changed in layer 1 only, heights untouched", got == [[1.8, 2.0], [2.2, 2.0]] and z == [";Z:0.2", ";Z:0.4"], (got, z))
    check("first layer: more filament = nozzle closer, less = further away", m.first_layer_offset(10, 0.2) == -0.018
          and m.first_layer_offset(-10, 0.2) == 0.022 and m.first_layer_offset(0, 0.25) == 0)
    f = d / "fl.gcode"
    steps = [{"tile": i, "value": v, "z_offset_change": m.first_layer_offset(v, 0.2)} for i, v in enumerate((-10, -5, 0, 5, 10), 1)]
    m.Path(str(f) + ".json").write_text(json.dumps({"kind": "first_layer", "filament": "Test PLA", "nozzle_mm": 0.6, "layer_height_mm": 0.2, "z_offset": -0.01, "steps": steps}))
    mid, more, end = (m.calibration_read(str(f), tile=t) for t in (3, 4, 5))
    check("first layer: middle tile = nothing to change", mid["settings"] == {} and "right as it is" in mid["note"], mid)
    check("first layer: +5 % -> Z offset 0.01 lower than before, named as a printer setting", more["settings"] == {"z_offset": "-0.02"}
          and more["z_offset_before"] == -0.01 and "Printer Settings" in more["note"] and "end of the range" not in more["note"], more)
    check("first layer: best tile at the end is pointed out", end["settings"] == {"z_offset": "-0.028"} and end["note"].startswith("best at the end"), end)
    try:
        m.calibration_read(str(f), tile=9)
        bad = False
    except ValueError:
        bad = True
    check("first layer: wrong tile refused, known as a level and for poor adhesion", bad and m.CALIB_LEVELS["first_layer"] == ("first_layer",)
          and m.CALIB_ORDER[-1] == "first_layer" and m.PROBLEM_TESTS["poor_adhesion"][0][0] == "first_layer" and "first_layer" in m.CALIB_READ)

    old = (m.CALIB_DIR, m.calibration_build, m.CALIB_KIND, m.patuner_call, m.PATUNER_URL)
    m.CALIB_DIR, m.CALIB_KIND = d / "calibration", {"pressure_advance_fine": "pressure_advance", "flow": "flow_tiles", "flow_fine": "flow_tiles"}
    cfg = d / "base.ini"
    ini = ('filament_settings_id = "{}"\nnozzle_diameter = {}\nnozzle_high_flow = 1\ntemperature = 215\nfilament_max_volumetric_speed = 24\n'
           'extrusion_multiplier = 1\nstart_filament_gcode = "M572 S0.02"\n')
    cfg.write_text(ini.format("Test PLA black", 0.6))
    calls = []

    def fake(kind, start=None, end=None, step=None, config=None, found=None, **kw):
        calls.append((kind, dict(found or {})))
        f = m.CALIB_DIR / f"{kind}_{len(calls)}.gcode"
        if kind == "flow_tiles":
            now = (found or {}).get("extrusion_multiplier", 1)
            steps = [{"tile": i, "value": v, "extrusion_multiplier": round(now * (1 + v / 100), 4)} for i, v in enumerate(m._steps(-6, 6, 2, kind), 1)]
        else:
            vals = {"temperature": [230, 225, 220, 215], "max_flow": [15, 20, 25, 30]}[kind]
            steps = [{"value": v, "z_from": 4 + 5 * i, "z_to": 9 + 5 * i} for i, v in enumerate(vals)]
        m.Path(str(f) + ".json").write_text(json.dumps({"kind": kind, "filament": "x", "nozzle_mm": 0.6, "steps": steps}))
        return {"ok": True, "file": str(f)}
    now = time.time()
    runs = {"/api/config": {"nozzle_diameter": 0.6},
            "/api/runs": {"runs": [{"filename": "run_3.npz", "mtime_unix": now - 60, "nozzle_temp": 225, "filament_label": "ePLA"},
                                   {"filename": "run_2.npz", "mtime_unix": now - 600, "nozzle_temp": 225},
                                   {"filename": "run_1.npz", "mtime_unix": now - 900, "nozzle_temp": 215},
                                   {"filename": "run_0.npz", "mtime_unix": now - 90000, "nozzle_temp": 225},
                                   {"filename": "../x.npz", "mtime_unix": now}]},
            "/api/flow/runs": {"runs": [{"filename": "flow_2.npz", "mtime_unix": now - 30, "nozzle_temp": 225}, {"filename": "flow_1.npz", "mtime_unix": now - 300, "nozzle_temp": 225}]},
            "/api/runs/run_3.npz/analyse": {"analysis": {"bd_k_opt": 0.0293, "bd_k_range": [0.028, 0.031]}}, "/api/runs/run_2.npz/analyse": {"analysis": {"bd_k_opt": 0.0305}},
            "/api/runs/run_1.npz/analyse": {"analysis": {"bd_k_opt": 0.0363}},
            "/api/flow/runs/flow_2.npz/analyse": {"analysis": {"recommended_max_flow": 22.95}}, "/api/flow/runs/flow_1.npz/analyse": {"analysis": {"recommended_max_flow": 22.1}}}
    asked = []

    def web(path, post=False, timeout=90):
        asked.append((path, post))
        if not m.PATUNER_PATHS.fullmatch(path):
            raise ValueError(path)
        return runs[path]
    try:
        bad = 0
        for url, path in (("http://192.168.1.5:8765", "/api/runs"), ("http://127.0.0.1:8765", "/api/run"), ("http://127.0.0.1:8765", "/api/cancel"),
                          ("http://127.0.0.1:8765", "/api/runs/run_1.npz/annotate"), ("http://127.0.0.1:8765", "/api/runs/../x.npz/analyse")):
            m.PATUNER_URL = url
            try:
                m.patuner_call(path)
            except ValueError:
                bad += 1
        m.PATUNER_URL = "http://127.0.0.1:9"  # nothing listens there
        try:
            m.patuner_call("/api/runs", timeout=2)
        except RuntimeError as e:
            bad += "Start PATuner" in str(e)
        check("patuner: only this PC, only reading paths, clear message when it does not run", bad == 6, bad)
        m.calibration_build, m.patuner_call, m.PATUNER_URL = fake, web, old[4]
        s = m.calib_session_start("standard", str(cfg))
        m.calib_session_build(s)
        m.calib_session_read(s, 12)  # temperature 225
        r = m.patuner_results()
        check("patuner: mean of the runs at the newest temperature, median flow rounded down, nothing stored without apply",
              r["ok"] and r["pressure_advance"]["value"] == 0.03 and r["pressure_advance"]["from_runs"] == 2 and r["max_flow"]["value"] == 22.5 and "warning" not in r["max_flow"]
              and "another temperature" in r["pressure_advance"]["note"] and "stored" not in r and m.calib_sessions()[0]["results"].keys() == {"temperature"}
              and not any("x.npz" in p or "run_0" in p for p, _ in asked) and all(post == p.endswith("analyse") for p, post in asked), (r, asked))
        r = m.patuner_results(apply=True)
        s = m.calib_sessions()[0]
        check("patuner: stored as results of max flow and pressure advance, finer test skipped, next step is the flow test",
              r["stored"] == {"max_flow": 22.5, "pressure_advance": 0.03} and s["results"]["pressure_advance"]["source"] == "PATuner"
              and s["results"]["max_flow"]["values"] == {"filament_max_volumetric_speed": 22.5} and s["results"]["pressure_advance_fine"]["status"] == "skipped"
              and m.calib_next(s) == "flow" and "warning" not in r and "note" not in r and m.calib_found(s) == {"temperature": 225.0, "filament_max_volumetric_speed": 22.5, "pressure_advance": 0.03}, (r, s["results"]))
        m.calib_session_build(s)
        check("patuner: the next test is printed with the stored values", calls[-1] == ("flow_tiles", {"temperature": 225.0, "filament_max_volumetric_speed": 22.5, "pressure_advance": 0.03}), calls[-1])
        m.calib_session_read(s, tile=5)  # +2 % -> 1.02
        runs["/api/runs/run_3.npz/analyse"]["analysis"]["bd_k_opt"] = 0.0335
        r = m.patuner_results(apply=True)
        check("patuner: a changed value makes the later flow result outdated, spread of the runs warned", r["stored"]["pressure_advance"] == 0.032
              and r["outdated"] == ["flow"] and "differ" not in r["pressure_advance"].get("warning", "") and m.calib_sessions()[0]["results"]["flow"]["status"] == "outdated", r)
        runs["/api/runs/run_3.npz/analyse"]["analysis"]["bd_k_opt"] = 0.0293
        runs["/api/runs/run_2.npz/analyse"]["analysis"]["bd_k_opt"] = 0.04
        r = m.patuner_results()
        check("patuner: runs that differ a lot are pointed out", "differ by 0.011" in r["pressure_advance"]["warning"], r["pressure_advance"])
        runs["/api/flow/runs"]["runs"].append({"filename": "flow_0.npz", "mtime_unix": now - 400, "nozzle_temp": 225})
        runs["/api/flow/runs/flow_0.npz/analyse"] = {"analysis": {"recommended_max_flow": 17.0}}
        r = m.patuner_results()
        check("patuner: max flow = median of the runs, one low outlier does not decide, a wide spread is pointed out", r["max_flow"]["value"] == 22.0
              and r["max_flow"]["from_runs"] == 3 and "differ by" in r["max_flow"]["warning"] and "(17 to 22.95)" in r["max_flow"]["warning"] and "median" in r["max_flow"]["how"], r["max_flow"])
        runs["/api/flow/runs"]["runs"].pop()
        runs["/api/runs/run_2.npz/analyse"]["analysis"]["bd_k_opt"] = 0.0305
        runs["/api/config"]["nozzle_diameter"] = 0.4
        r = m.patuner_results(apply=True)
        check("patuner: another nozzle is refused", not r["ok"] and "0.4 mm nozzle" in r["error"], r)
        runs["/api/config"]["nozzle_diameter"] = 0.6
        for x in runs["/api/runs"]["runs"] + runs["/api/flow/runs"]["runs"]:
            x["nozzle_temp"] = 240 if x.get("nozzle_temp") == 225 else x.get("nozzle_temp")
        r = m.patuner_results(apply=True)
        check("patuner: measured at another temperature than the calibration = warning", "measured at 240 deg C, the calibration prints at 225" in r["warning"], r.get("warning"))
        r = m.patuner_results(hours=0.001)
        check("patuner: no recent run = clear answer", not r["ok"] and "no run" in r["error"], r)

        s = m.calib_sessions()[0]
        m.calib_session_build(s)
        m.calib_session_read(s, tile=4)  # flow 1.00
        rep = m.calibration_report()
        md = rep["markdown"]
        check("report: values before / after, tests with source, readings, file kept under a new name",
              "| Pressure advance (s) | 0.02 | 0.03 |" in md and "| Nozzle temperature (deg C) | 215 | 225 |" in md and "| pressure advance | done | pressure advance 0.03 | PATuner |" in md
              and "| pressure advance fine | skipped |" in md and "height 12 mm" in md and "tile / line 4" in md and md.startswith("# Filament calibration: Test PLA black")
              and m.Path(rep["file"]).read_text(encoding="utf-8") == md and m.Path(rep["file"]).parent.name == "reports" and "All tests of this level are done" in md, md)
        check("report: without writing only the text", "file" not in m.calibration_report(write=False) and len(list((m.CALIB_DIR / "reports").glob("*.md"))) == 1)

        # Same filament, another colour.
        cfg2 = d / "white.ini"
        cfg2.write_text(ini.format("Test PLA white", 0.6))
        w = m.calib_session_start("recheck", str(cfg2), like="Test PLA black")
        check("new colour: results taken over, temperature and flow wait for their own test",
              [x for x in m.calib_steps(w)] == [("temperature", "copied"), ("flow", "copied")] and w["like"] == "Test PLA black"
              and w["results"]["pressure_advance"]["status"] == "done" and w["results"]["pressure_advance"]["copied_from"] == "Test PLA black"
              and m.calib_found(w)["pressure_advance"] == 0.03 and m.calib_next(w) == "temperature", w["results"])
        v = m.calib_view(w)
        check("new colour: status shows what was reused", v["like"] == "Test PLA black" and {x["test"] for x in v["reused"]} == {"max_flow", "pressure_advance"}
              and "copied_note" in v and "reused_note" not in v, v)
        m.calib_session_build(w)
        check("new colour: the temperature test is built around the other filament's value", calls[-1] == ("temperature", {"temperature": 225.0}), calls[-1])
        q = m.calib_session_read(w, 12)  # 225 again
        check("new colour: same temperature keeps the reused results", q["stored"] and q["outdated"] == [] and w["results"]["temperature"]["status"] == "done"
              and w["results"]["pressure_advance"]["status"] == "done" and m.calib_next(w) == "flow")
        m.calib_session_build(w)
        check("new colour: the flow test starts from the other filament's multiplier", calls[-1][0] == "flow_tiles" and calls[-1][1]["extrusion_multiplier"] == 1.0
              and calls[-1][1]["pressure_advance"] == 0.03, calls[-1])
        m.calib_session_read(w, tile=5)
        fin = m.calibration_report(filament="white", write=False)["markdown"]
        check("new colour: report names the source of the reused values", "| Based on | Test PLA black (results taken over) |" in fin
              and "taken over from Test PLA black" in fin and m.calib_next(w) is None, fin)
        cfg3 = d / "red.ini"
        cfg3.write_text(ini.format("Test PLA red", 0.6))
        rd = m.calib_session_start("recheck", str(cfg3), like="black")
        m.calib_session_build(rd)
        q = m.calib_session_read(rd, 6)  # 230: hotter than the reference
        v = m.calib_view(rd)
        check("new colour: another temperature makes the reused pressure advance and max flow outdated", set(q["outdated"]) == {"max_flow", "pressure_advance"}
              and "pressure_advance" not in m.calib_found(rd) and "reused_note" in v and [x["status"] for x in v["reused"]] == ["outdated", "outdated"], (q, v))
        bad = 0
        cfg4 = d / "n4.ini"
        cfg4.write_text(ini.format("Test PLA green", 0.4))
        for fn in (lambda: m.calib_session_start("recheck", str(cfg4), like="black"), lambda: m.calib_session_start("recheck", str(cfg2), like="white"),
                   lambda: m.calib_session_start("recheck", str(cfg2), like="nothing"), lambda: m.calib_session_start("recheck", str(cfg3), like="white")):
            try:
                fn()
            except ValueError:
                bad += 1
        check("new colour: other nozzle, itself, unknown filament and a second source refused", bad == 4 and not m.calib_session_file("Test PLA green", 0.4, True).exists(), bad)
        r = m.calibration_cycle("start", config=str(cfg4.with_name("blue.ini")) if (cfg4.with_name("blue.ini").write_text(ini.format("Test PLA blue", 0.6)) or True) else None, like="black")
        check("new colour: the tool chooses level recheck by itself", r["level"] == "recheck" and [x["status"] for x in r["steps"]] == ["copied", "copied"], r)
        # a test built outside the session (calibration_build) can be entered with file=
        m.CALIB_DIR = d / "adopt"
        (m.CALIB_DIR / "sessions").mkdir(parents=True)
        cfg9 = d / "adopt.ini"
        cfg9.write_text(ini.format("Adopt PLA", 0.6))
        s9 = m.calib_session_start("first_layer", str(cfg9))
        side = lambda name, **kw: m.Path(str(m.CALIB_DIR / name) + ".json").write_text(json.dumps(
            {"kind": "first_layer", "filament": "Adopt PLA", "nozzle_mm": 0.6, "layer_height_mm": 0.2, "z_offset": 0.0, "steps": steps, "created": "2026-12-26 09:43", **kw}))
        side("fl_ok.gcode"); side("fl_other.gcode", filament="Other PLA"); side("fl_04.gcode", nozzle_mm=0.4); side("temp.gcode", kind="temperature")
        (m.CALIB_DIR / "broken.gcode.json").write_text("{")
        r = m.calibration_result(tile=3)
        check("adopt: no test in the session = error that names only the fitting test file", r["ok"] is False and r["error"] == "no test built for first_layer"
              and [m.Path(x["file"]).name for x in r["test_files"]] == ["fl_ok.gcode"] and "file" in r["hint"] and not m.calib_sessions()[0]["tests"], r)
        bad = []
        for name in ("fl_other.gcode", "fl_04.gcode", "temp.gcode", "missing.gcode"):
            try:
                m.calibration_result(tile=3, file=str(m.CALIB_DIR / name))
            except (ValueError, FileNotFoundError) as e:
                bad.append(str(e))
        check("adopt: other filament, other nozzle, other kind of test and a missing file refused, nothing stored", len(bad) == 4 and "Other PLA" in bad[0]
              and "0.4 mm" in bad[1] and "temperature test" in bad[2] and "no step list" in bad[3] and not m.calib_sessions()[0]["results"], bad)
        r = m.calibration_result(tile=4, file=str(m.CALIB_DIR / "fl_ok.gcode") + ".json")
        s9 = m.calib_sessions()[0]
        check("adopt: fitting file taken into the session and read, marked as taken over", r["ok"] and r["stored"] and r["step"] == "first_layer" and "taken_over" in r
              and s9["results"]["first_layer"]["values"] == {"z_offset": "-0.01"} and s9["results"]["first_layer"]["adopted"] is True
              and m.Path(s9["results"]["first_layer"]["test"]).name == "fl_ok.gcode" and s9["history"][-1]["test"] == "fl_ok.gcode", (r, s9["results"]))
        r = m.calibration_result(tile=3, test="first_layer")
        check("adopt: a later reading of the same test needs no file again", r["ok"] and r["stored"] and m.calib_sessions()[0]["results"]["first_layer"]["values"] == {}, r)
    finally:
        m.CALIB_DIR, m.calibration_build, m.CALIB_KIND, m.patuner_call, m.PATUNER_URL = old


def offline_v271():
    """v2.7.1: stand check (centre of mass against the contact outline), feedback insights (arithmetic on saved
    ratings, warning in the preflight), plate fill (count from the row packing, per part figures), strength by load."""
    import json, tempfile

    def box(x0, y0, z0, x1, y1, z1):
        """12 triangles of a box, outward normals."""
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        return [(v[a], v[b], v[c]) for a, b, c in f]
    cube, pin = m.stand_check(box(0, 0, 0, 20, 20, 20)), m.stand_check(box(100, 50, 5, 104, 54, 85))
    check("stand: cube tips at 45 degrees, no finding", cube["lean_deg"] == 45.0 and cube["severity"] is None
          and cube["centre_height_mm"] == 10.0 and cube["margin_mm"] == 10.0 and cube["contact_mm"] == [20.0, 20.0], cube)
    check("stand: tall pin anywhere in space = high, with advice", pin["severity"] == "high" and pin["lean_deg"] == 2.9
          and pin["centre_height_mm"] == 40.0 and "brim" in pin["advice"], pin)
    mid = m.stand_check(box(0, 0, 0, 10, 10, 40))
    tee = m.stand_check(box(0, 0, 0, 4, 4, 30) + box(0, 0, 30, 60, 4, 34))
    edge = m.stand_check([((0, 0, 0), (10, 0, 0), (5, 5, 10)), ((10, 0, 0), (0, 0, 0), (5, -5, 10)), ((0, 0, 0), (5, 5, 10), (5, -5, 10)), ((10, 0, 0), (5, -5, 10), (5, 5, 10))])
    check("stand: 1:4 block = medium, overhanging arm = centre outside the contact area, edge contact = high", mid["severity"] == "medium" and mid["lean_deg"] == 14.0
          and tee["severity"] == "high" and tee["margin_mm"] < 0 and "outside" in tee["advice"] and edge["severity"] == "high" and "point or a line" in edge["advice"], (mid, tee, edge))
    check("stand: open or empty mesh gives no figure", m.stand_check([]) is None and m.stand_check(box(0, 0, 0, 5, 5, 5)[:2]) is None)
    r = m.printability_check([{"name": "pin", "triangles": box(0, 0, 0, 4, 4, 80)}, {"name": "cube", "triangles": box(0, 0, 0, 20, 20, 20)}], 0.4)
    check("stand: part of the printability check, thin wall summary unchanged", r["objects"][0]["stand"]["severity"] == "high" and r["objects"][1]["stand"]["severity"] is None
          and set(r["objects"][0]["summary"]) == {"high", "medium"} and "stand" in r["rules"], r["objects"][0].get("stand"))
    check("stand: outline of scattered points", m.hull_2d([(0, 0), (4, 0), (4, 3), (0, 3), (2, 1), (4, 0)]) == [(0, 0), (4, 0), (4, 3), (0, 3)] and m.hull_2d([(1, 1), (1, 1)]) == [(1, 1)])

    def fb(rating, fil="Test PLA @CORE", pr="CORE One HF0.6", **kw):
        """One saved result."""
        st = kw.pop("settings", {})
        return {"created": kw.pop("created", "2026-12-01 10:00:00"), "rating": rating, "presets": {"filament": fil, "printer": pr, "print": "0.2"}, "settings": st, **kw}
    rows = [fb(2, issues=["Warping"], settings={"bed_temperature": "55", "perimeters": "2"}, adhesion=1, surface=4, created="2026-12-06 10:00:00"),
            fb(1, issues=["warping", "stringing"], settings={"bed_temperature": "55", "perimeters": "2"}, adhesion=2, surface=4),
            fb(5, settings={"bed_temperature": "65", "perimeters": "2"}, adhesion=5, surface=5),
            fb(4, settings={"bed_temperature": "65", "perimeters": "3"}, adhesion=4, surface=4, created="2026-11-20 10:00:00"),
            fb(5, fil="Other PETG", issues=["warping"]), {"created": "x", "notes": "no rating"}]
    i = m.feedback_insights("test pla", rows=rows)
    check("insights: only the named filament, counts and mean", i["prints"] == 4 and i["mean_rating"] == 3.0 and i["good"] == 2 and i["poor"] == 2
          and i["newest"] == "2026-12-06 10:00:00" and i["oldest"] == "2026-11-20 10:00:00", i)
    check("insights: weakest area, issue seen twice (case ignored), single issue left out", i["weakest"] == "adhesion" and i["areas"]["adhesion"] == {"mean": 3.0, "prints": 4}
          and i["issues"] == [{"issue": "warping", "prints": 2}], (i.get("weakest"), i["issues"]))
    check("insights: value with clearly better ratings named, value with one print or no difference not", i["settings"] == [{"key": "bed_temperature",
          "better": {"value": "65", "mean_rating": 4.5, "prints": 2}, "worse": {"value": "55", "mean_rating": 1.5, "prints": 2}}], i["settings"])
    check("insights: trend newer against older, warning for two poor prints in a row", i["trend"] == {"newer": 1.5, "older": 4.5, "direction": "worse"}
          and i["warning"] == "the last 2 prints with test pla were rated 2 and 1 of 5", (i["trend"], i.get("warning")))
    j = m.feedback_insights("test pla", rows=[fb(4, issues=["stringing"]), fb(3, issues=["Stringing "]), fb(5)])
    k = m.feedback_insights("nothing", rows=rows)
    a = m.feedback_insights(None, "core one", rows=rows)
    check("insights: repeated issue warns without poor ratings, unknown filament = empty, printer filter", j["warning"] == "stringing in 2 of the last 3 prints with test pla"
          and "trend" not in j and k["prints"] == 0 and "warning" not in k and a["prints"] == 5 and a["scope"] == "core one", (j.get("warning"), k, a["prints"]))
    old = (m.Slicer.feedback_list, m.prusalink_get, m.risk_check_of, m.load_spools)
    d = m.Path(tempfile.mkdtemp())
    g = d / "t.gcode"
    g.write_text("G1 X1\n; prusaslicer_config = begin\n; filament_settings_id = \"Test PLA @CORE\"\n; filament_type = PLA\n; nozzle_diameter = 0.6\n; prusaslicer_config = end\n")
    try:
        m.Slicer.feedback_list = classmethod(lambda cls, query=None, limit=20: rows)
        m.prusalink_get = lambda path, **kw: {"printer": {"state": "IDLE"}, "telemetry": {"material": "PLA"}, "nozzle_diameter": 0.6}
        m.risk_check_of = lambda f: {"checked": "now", "summary": {}}
        m.load_spools = lambda: []
        pf = m.preflight(str(g))
        past = [c for c in pf["checks"] if c["check"] == "past prints"]
        check("insights: preflight warns about the last prints with this filament, never blocks", len(past) == 1 and past[0]["status"] == "warn"
              and "rated 2 and 1" in past[0]["detail"] and pf["ok"] and not pf["blockers"], pf)
        m.Slicer.feedback_list = classmethod(lambda cls, query=None, limit=20: rows[2:])
        check("insights: no warning in the preflight when the last prints were fine", not [c for c in m.preflight(str(g))["checks"] if c["check"] == "past prints"])
    finally:
        m.Slicer.feedback_list, m.prusalink_get, m.risk_check_of, m.load_spools = old

    s, notes, lv, ld = m.strength_settings()
    check("strength: default = firm, any direction, Gyroid", (lv, ld) == ("firm", "any") and [(k, v) for k, v, _ in s] == [("perimeters", "4"), ("top_solid_layers", "5"),
          ("bottom_solid_layers", "4"), ("fill_density", "25%"), ("fill_pattern", "Gyroid")] and len(notes) == 1, s)
    s, notes, lv, ld = m.strength_settings("heavy", "a hook that bends")
    check("strength: bending adds a wall and names the orientation, heavy names the material", ld == "bend" and dict((k, v) for k, v, _ in s)["perimeters"] == "7"
          and "+1 for this load" in s[0][2] and any(n.startswith("Orientation:") for n in notes) and any("PETG" in n for n in notes), (s, notes))
    s, _, _, ld = m.strength_settings("light", "pressure from above")
    vals = dict((k, v) for k, v, _ in s)
    check("strength: pressing = Cubic, thicker faces, denser", ld == "press" and vals == {"perimeters": "3", "top_solid_layers": "5", "bottom_solid_layers": "4", "fill_density": "25%", "fill_pattern": "Cubic"}, vals)
    bad = 0
    for lv_, ld_ in (("extreme", None), (None, "sideways wobble")):
        try:
            m.strength_settings(lv_, ld_)
        except ValueError:
            bad += 1
    check("strength: unknown level or load refused, twist and impact known", bad == 2 and m.strength_settings(None, "torque")[3] == "twist" and m.strength_settings(None, "shock")[3] == "impact")
    r = m.recommend_profile("strong", level="heavy", load="twist", current={"perimeters": "8", "fill_pattern": "gyroid"}, base=str(d))
    check("strength: part of the recommendation for 'strong', fitting values left out of the batch", r["ok"] and r["strength"] == {"level": "heavy", "load": "twist"}
          and r["proposed_batch"] == {"top_solid_layers": "6", "bottom_solid_layers": "5", "fill_density": "40%"} and any("Orientation" in n for n in r["notes"])
          and len(r["notes"]) > len(m.PURPOSES["strong"]["notes"]), r.get("proposed_batch"))
    r0, r1 = m.recommend_profile("strong", base=str(d)), m.recommend_profile("draft", load="bend", base=str(d))
    check("strength: without level and load the recommendation is as before; other purposes say that load is not used", "strength" not in r0
          and [x["proposed"] for x in r0["settings"]] == [v for _, v, _ in m.PURPOSES["strong"]["settings"]] and "only" in r1["ignored"] and "strength" not in r1, (r0.get("strength"), r1.get("ignored")))

    stl = d / "part.stl"
    stl.write_text("solid p\n" + "".join("facet normal 0 0 0\nouter loop\n" + "".join(f"vertex {p[0]} {p[1]} {p[2]}\n" for p in t) + "endloop\nendfacet\n" for t in box(0, 0, 0, 100, 60, 5)) + "endsolid p\n")
    oldp = (m.ini_profile, m.read_config_file, m.plate_build, m.latest_gcode)
    cfgs, built = {"bed_shape": "0x0,250x0,250x220,0x220", "brim_width": "0", "skirts": "0"}, []
    est = {1: ("10m 0s", "5.00"), 6: ("48m 0s", "29.40"), 5: ("41m 0s", "24.60")}
    fails = set()

    def fake_build(models, config=None, overrides=None, spacing=6.0, name=None, export="3mf", wait_s=100, out_dir=None):
        n = models[0]["copies"]
        built.append((n, spacing, export, bool(out_dir)))
        if n in fails:
            return {"ok": False, "file": f"x{n}.3mf", "slice": {"ok": False, "error": "object outside the bed"}}
        return {"ok": True, "file": f"x{n}.3mf", "slice": {"ok": True, "estimates": {"estimated printing time (normal mode)": est[n][0], "filament used [g]": est[n][1]}}}
    try:
        m.ini_profile = lambda name, base, overrides, validate=False, out_dir=None: {"file": "x.ini", "changed": [], "skipped": []}
        m.read_config_file = lambda f: (cfgs, None)
        m.plate_build, m.latest_gcode = fake_build, lambda: m.Path("x.gcode")
        r = m.plate_fill(str(stl), slice=False)
        check("fill: 100 x 60 mm on 250 x 220 = 2 x 3 copies, nothing sliced for the count alone", r["copies"] == 6 and r["ok"] and not built and r["spacing_mm"] == 6.0 and r["edge_mm"] == 2.0, r)
        r = m.plate_fill(str(stl))
        check("fill: one copy and the full plate sliced, time and filament per part", r["compared"] and r["single"] == {"seconds": 600, "grams": 5.0}
              and r["full_plate"] == {"seconds": 2880, "grams": 29.4, "per_part_seconds": 480, "per_part_grams": 4.9} and r["time_saved_per_part_pct"] == 20.0
              and r["filament_saved_per_part_pct"] == 2.0 and r["plate_file"] == "x6.3mf" and built == [(1, 6.0, "gcode", True), (6, 6.0, "gcode", False)], (r, built))
        fails.add(6)
        r = m.plate_fill(str(stl))
        check("fill: a plate that does not slice is tried with one copy less", r["copies"] == 5 and r["tried"] == [6, 5] and r["full_plate"]["per_part_seconds"] == 492, r)
        cfgs.update(brim_width="5", skirts="1", skirt_distance="2", complete_objects="1")
        r = m.plate_fill(str(stl), slice=False)
        check("fill: brim and skirt take room (fewer copies), sequential printing warned", r["copies"] == 4 and r["spacing_mm"] == 11.0 and r["edge_mm"] == 11.0 and "sequential" in r["warning"] and r["compared"] is False, r)
        r1, r2 = m.plate_fill(str(stl), slice=False, max_copies=3), None
        cfgs.update(bed_shape="0x0,90x0,90x50,0x50")
        r2 = m.plate_fill(str(stl), slice=False)
        bad = 0
        for kw in ({"max_copies": 0}, {"max_copies": 500}):
            try:
                m.plate_fill(str(stl), slice=False, **kw)
            except ValueError:
                bad += 1
        check("fill: limit kept and said, part larger than the bed = clear answer, wrong limit refused", r1["copies"] == 3 and r1["limit_reached"] and r2["ok"] is False
              and r2["copies"] == 0 and "not even one" in r2["error"] and bad == 2, (r1, r2))
    finally:
        m.ini_profile, m.read_config_file, m.plate_build, m.latest_gcode = oldp

    # default settings = the presets selected in PrusaSlicer (#50)
    ap = d / "appdata"
    for sub_ in ("vendor", "filament", "print", "printer"):
        (ap / sub_).mkdir(parents=True)
    (ap / "PrusaSlicer.ini").write_text("[presets]\nprint = 0.20 FAST @X\nfilament = My PLA\nfilament_1 = Other\nprinter = Printer X\n[other]\nprint = wrong\n")
    (ap / "vendor" / "V.ini").write_text("[print:*base*]\nlayer_height = 0.2\nperimeters = 2\n[print:0.20 FAST @X]\ninherits = *base*\nperimeters = 3\ncompatible_printers_condition = a\n"
                                         "[printer_model:X]\nname = no preset\n[printer:Printer X]\nbed_shape = 0x0,250x0,250x220,0x220\nnozzle_diameter = 0.6\n[filament:My PLA]\ntemperature = 200\n")
    (ap / "filament" / "My PLA.ini").write_text("# user preset\ntemperature = 235\ninherits = Generic PLA\nfilament_settings_id = \"My PLA\"\ncompatible_printers = \n")
    keep = (m.SELECTED_FILE, m.CONFIG_FROM_PRESETS, m.latest_gcode, m.selected_config)
    try:
        m.SELECTED_FILE = d / "sel" / "_selected.ini"
        names = m.selected_presets(ap)
        fp, fs = m.full_preset("print", "0.20 FAST @X", ap), m.full_preset("filament", "My PLA", ap)
        check("presets: selection read from [presets] only, system preset with parents, user preset before the bundle", names == {"print": "0.20 FAST @X", "filament": "My PLA", "printer": "Printer X"}
              and fp[1] == "system" and fp[0]["perimeters"] == "3" and fp[0]["layer_height"] == "0.2" and fs[1] == "user" and fs[0]["temperature"] == "235", (names, fp, fs))
        f1 = m.selected_config(ap, complete=False)
        c1 = m.read_config_file(f1)[0]
        check("presets: one settings file from the three presets, named, without bundle-only keys", f1 == m.SELECTED_FILE and c1["perimeters"] == "3" and c1["temperature"] == "235"
              and c1["nozzle_diameter"] == "0.6" and c1["print_settings_id"] == "0.20 FAST @X" and c1["filament_settings_id"] == "My PLA" and c1["printer_settings_id"] == "Printer X"
              and not [k for k in c1 if k.startswith("compatible_") or k == "inherits"] and "My PLA (user)" in f1.read_text(), c1)
        t1 = f1.stat().st_mtime_ns
        m.selected_config(ap, complete=False)
        same = f1.stat().st_mtime_ns == t1
        time.sleep(0.02)
        (ap / "filament" / "My PLA.ini").write_text("temperature = 240\n")
        m.os.utime(ap / "filament" / "My PLA.ini", (time.time() + 5, time.time() + 5))
        c2 = m.read_config_file(m.selected_config(ap, complete=False))[0]
        check("presets: file kept while nothing changed, rebuilt after a preset was saved", same and c2["temperature"] == "240", (same, c2.get("temperature")))
        bad = 0
        for txt in ("[presets]\nprint = 0.20 FAST @X\nfilament = My PLA\n", "[presets]\nprint = *base*\nfilament = My PLA\nprinter = Printer X\n", "[presets]\nprint = Gone\nfilament = My PLA\nprinter = Printer X\n"):
            (ap / "PrusaSlicer.ini").write_text(txt)
            try:
                m.selected_config(ap, complete=False)
            except ValueError:
                bad += 1
        check("presets: nothing selected, a template or a missing preset = clear error", bad == 3, bad)
        m.latest_gcode = lambda folder=None: m.Path("newest.gcode")
        m.selected_config = lambda base_dir=None, complete=True: m.Path("selected.ini")
        m.CONFIG_FROM_PRESETS = True
        a_ = m.default_config()
        m.selected_config = lambda base_dir=None, complete=True: (_ for _ in ()).throw(FileNotFoundError("no folder"))
        b_ = m.default_config()
        m.CONFIG_FROM_PRESETS = False
        m.selected_config = lambda base_dir=None, complete=True: m.Path("selected.ini")
        check("presets: default settings = the selected presets, the newest export only as a fallback or when switched off",
              (a_.name, b_.name, m.default_config().name) == ("selected.ini", "newest.gcode", "newest.gcode"), (a_, b_))
    finally:
        m.SELECTED_FILE, m.CONFIG_FROM_PRESETS, m.latest_gcode, m.selected_config = keep
    # sequential printing: counted with the head clearance, never sliced
    oldp = (m.ini_profile, m.read_config_file, m.plate_build, m.latest_gcode, m.default_config)
    cfgs, built = {"bed_shape": "0x0,250x0,250x220,0x220", "brim_width": "0", "skirts": "0", "complete_objects": "1", "extruder_clearance_radius": "75"}, []
    try:
        m.ini_profile = lambda name, base, overrides, validate=False, out_dir=None: {"file": "x.ini", "changed": [], "skipped": []}
        m.read_config_file = lambda f: (cfgs, None)
        m.plate_build = lambda *a, **k: built.append(a) or {"ok": True}
        m.default_config = lambda: m.Path("x.ini")
        r = m.plate_fill(str(stl))
        check("fill: sequential printing = counted with the head clearance, not sliced, said clearly", r["copies"] == 2 and r["spacing_mm"] == 75.0 and r["compared"] is False
              and not built and "sequential" in r["warning"] and "collide" in r["warning"] and r["config"].endswith("x.ini"), r)
    finally:
        m.ini_profile, m.read_config_file, m.plate_build, m.latest_gcode, m.default_config = oldp


def offline_v272():
    """v2.7.2: flow blocks. Places for sequential printing keep the head clearance; only the blocks' own filament is
    scaled, never the raft; a file that is not printed one after another fails the self-check; the row is built around a
    multiplier of 1.0 and ends with the preset's own value; build and reading end to end with a simulated slicer."""
    import json, os, tempfile
    cfg = {"bed_shape": "0x0,250x0,250x220,0x220", "extruder_clearance_radius": "75"}
    slots = m.sequential_slots(cfg, (26, 26), 1.5)
    gaps = [max(abs(a[0] - b[0]), abs(a[1] - b[1])) - 26 for i, a in enumerate(slots) for b in slots[i + 1:]]
    check("blocks: 6 places on a 250 x 220 bed, 77 mm apart, back row first, inside the bed", len(slots) == 6 and min(gaps) == 77.0
          and slots[0][1] > slots[3][1] and slots[0][0] < slots[1][0] < slots[2][0]
          and all(6.5 <= x and x + 26 <= 243.5 and 6.5 <= y and y + 26 <= 213.5 for x, y in slots), (slots, gaps))
    check("blocks: a small bed has fewer places, a wide clearance one", len(m.sequential_slots({"bed_shape": "0x0,180x0,180x180,0x180", "extruder_clearance_radius": "75"}, (26, 26), 1.5)) == 4
          and len(m.sequential_slots({**cfg, "extruder_clearance_radius": "200"}, (26, 26), 1.5)) == 1)
    try:
        m.sequential_slots({"bed_shape": cfg["bed_shape"], "extruder_clearance_radius": "0"}, (26, 26))
        check("blocks: no clearance radius = refused", False)
    except ValueError as e:
        check("blocks: no clearance radius = refused", "clearance radius" in str(e), e)

    def sliced(places, mixed=False, raft=True):
        """What PrusaSlicer would write: per place a raft (2 layers) and a part (3 layers), one after another."""
        lines, z = ["G90", "M83", "G1 X5 Y-3 F3000", "G1 X60 E9 ; purge"], 0
        order = [(i, n) for i in range(len(places)) for n in range(1, 6)]
        if mixed:
            order = [(i, n) for n in range(1, 6) for i in range(len(places))]
        for i, n in order:
            x, y = places[i]
            kind = "Support material" if n == 1 else "Support material interface" if n == 2 else "Solid infill" if n < 5 else "Top solid infill"
            if n <= 2 and not raft:
                continue
            lines += [";LAYER_CHANGE", f";Z:{n * 0.2:.1f}", f"G1 Z{n * 0.2:.1f} F720", f";TYPE:{kind}", f"G1 X{x + 2:.3f} Y{y + 2:.3f} F9000", "G1 E.7 F2400",
                      f"G1 X{x + 24:.3f} Y{y + 2:.3f} E1.5 F3000", f"G1 X{x + 24:.3f} Y{y + 24:.3f} E1.5", "G1 E-.7 F2400"]
        return "\n".join(lines + ["G1 X200 Y200 F9000", "; filament used [mm] = 1"]) + "\n"
    d = tempfile.mkdtemp()
    src, dst = os.path.join(d, "a.gcode"), os.path.join(d, "b.gcode")
    boxes = [(x - 7.5, y - 7.5, x + 33.5, y + 33.5) for x, y in slots[:3]]
    open(src, "w").write(sliced(slots[:3]))
    m.scale_blocks(src, dst, boxes, [0.9, 1.0, 1.1])
    a, b = m.measure_blocks(src, boxes), m.measure_blocks(dst, boxes)
    check("blocks: every layer of the part scaled, the raft untouched", [round(x[1], 4) for x in b] == [8.1, 9.0, 9.9] and [x[0] for x in b] == [6.0, 6.0, 6.0]
          and [x[:2] for x in a] == [(6.0, 9.0)] * 3 and [x[4] for x in b] == [1.0] * 3, (a, b))
    ch = [(x, y) for x, y in zip(open(src).read().splitlines(), open(dst).read().splitlines()) if x != y]
    check("blocks: only extruding moves of the parts change, no retraction, no purge", len(ch) == 18 and all(" E1.5" in x and any(v in y for v in ("E1.35000", "E1.50000", "E1.65000")) for x, y in ch), ch[:3])
    check("blocks: one after another is recognised", m.blocks_one_by_one(b) is True)
    open(src, "w").write(sliced(slots[:3], mixed=True))
    check("blocks: layer by layer (not sequential) is recognised", m.blocks_one_by_one(m.measure_blocks(src, boxes)) is False)
    check("blocks: a missing block fails", m.blocks_one_by_one(m.measure_blocks(src, boxes + [(0, 0, 1, 1)])) is False)
    # Build and read, with the slicer replaced by the synthetic file above.
    keep = (m.CALIB_DIR, m.slice_file, m.write_plate_3mf, m.ini_profile, m._force_ini, m.read_config_file, m.prusalink_get, m.default_config)
    base = {"bed_shape": cfg["bed_shape"], "extruder_clearance_radius": "75", "extruder_clearance_height": "33", "nozzle_diameter": "0.6", "layer_height": "0.2",
            "filament_diameter": "1.75", "temperature": "235", "use_relative_e_distances": "1", "extrusion_multiplier": "1.01", "raft_expansion": "1.5",
            "raft_contact_distance": "0.25", "support_material_contact_distance": "0.22", "filament_max_volumetric_speed": "20", "min_fan_speed": "80",
            "filament_settings_id": '"Test ePLA"', "complete_objects": "0", "raft_layers": "0", "fill_density": "15%", "fill_pattern": "gyroid", "perimeters": "2",
            "top_solid_layers": "5", "bottom_solid_layers": "4", "brim_width": "0", "support_material": "0", "skirts": "1", "ironing": "0", "fuzzy_skin": "none",
            "spiral_vase": "0"}
    seen = {}

    def fake_profile(name, src_, over, validate=True, out_dir=None):
        seen["over"] = dict(over)
        return {"file": "calib.ini", "skipped": []}

    def fake_plate(path, placed, where, full):
        seen["placed"], seen["where"] = placed, [(x, y) for _, x, y in where]

    def fake_slice(proj, a_, b_, wait_s=0, dont_arrange=False, out=None):
        open(out, "w").write(sliced(seen["where"], mixed=seen.get("mixed", False), raft=seen.get("raft", True)))
        seen["dont_arrange"] = dont_arrange
        return {"ok": True, "state": "done"}

    def offline_printer(path):
        raise OSError("offline")
    try:
        m.CALIB_DIR = __import__("pathlib").Path(d) / "calibration"
        m.slice_file, m.write_plate_3mf, m.ini_profile, m._force_ini = fake_slice, fake_plate, fake_profile, lambda f, forced: None
        m.read_config_file = lambda p: ({**base, **(seen.get("drift", {}) if str(p).endswith(".gcode") else {})}, None)
        m.prusalink_get, m.default_config = offline_printer, (lambda: "base.ini")
        r = m.calibration_build("flow_blocks")
        o = seen["over"]
        check("blocks: default = 0.90 to 1.10 around a multiplier of 1.0, the last block has the preset's value", r["ok"] and [s["value"] for s in r["steps"]] == [-10, -5, 0, 5, 10, 1.0]
              and [s["extrusion_multiplier"] for s in r["steps"]] == [0.9, 0.95, 1.0, 1.05, 1.1, 1.01] == r["multipliers"] and r["places"] == 6 and r["extrusion_multiplier"] == 1.01
              and r["reference_block"] == 6 and "block 6" in r["reference_note"] and "(1.01)" in r["reference_note"]
              and [s.get("reference", False) for s in r["steps"]] == [False] * 5 + [True]
              and all(s["ok"] and abs(s["measured"] - s["value"]) < 0.05 and s["raft_mm"] == 6.0 for s in r["steps"]), r)
        check("blocks: printed one after another on rafts, solid, one wall, the user's speeds untouched", o["complete_objects"] == "on" and o["raft_layers"] == "4"
              and o["fill_density"] == "100%" and o["perimeters"] == "1" and o["support_material"] == "off" and o["raft_contact_distance"] == "0.22"
              and not any("speed" in k or "fan" in k for k in o) and seen["dont_arrange"] is True and r["one_by_one"] is True and r["sequential"] is True, o)
        check("blocks: placed with the head clearance, 5 mm thick, notches 1 to 6, the preset's block in front on the right", seen["where"] == m.sequential_slots(base, (26, 26), 1.5)
              and seen["where"][5][0] > seen["where"][4][0] and seen["where"][5][1] < seen["where"][0][1]
              and [nm for nm, _ in seen["placed"]] == [f"block_{i}" for i in range(1, 7)] and r["block_mm"] == 5.0 and r["clearance_radius_mm"] == 75
              and all(m.mesh_stats(ts)["size_mm"] == [26.0, 26.0, 5.0] for _, ts in seen["placed"]), seen["where"])
        fk = m.filament_keys(base)
        check("blocks: no setting of the filament preset is overridden, and the finished file is compared with it", not (set(o) & fk) and "temperature" not in o
              and fk == {"filament_diameter", "temperature", "extrusion_multiplier", "filament_max_volumetric_speed", "min_fan_speed"}
              and r["filament_settings"] == {"preset": "Test ePLA", "compared": 5, "changed": {}} and r["test_temperature"] == 235
              and "22.0 mm3/s" in r["flow_note"] and "limit of 20" in r["flow_note"] and "max_flow_for_test" not in r, (o, r.get("filament_settings")))
        check("blocks: numbers are compared as numbers, texts as texts", m.filament_changes({"a": "0.20", "b": "x", "c": "1,2"}, {"a": ".2", "b": "y", "c": "1,2.0"}, {"a", "b", "c"}) == {"b": ["x", "y"]})
        r0 = m.calibration_build("flow_blocks", found={"extrusion_multiplier": 1.2, "temperature": 250, "pressure_advance": 0.05})
        check("blocks: values of a running calibration are not used", r0["ok"] and r0["steps"][-1]["extrusion_multiplier"] == 1.01 and r0["printed_with"] == {}
              and r0["test_temperature"] == 235, r0)
        try:
            m.calibration_build("flow_blocks", temperature=240)
            check("blocks: an own temperature = refused", False)
        except ValueError as e:
            check("blocks: an own temperature = refused", "filament preset" in str(e), e)
        f1 = r["file"]
        mid, edge, same = m.calibration_read(f1, tile=4), m.calibration_read(f1, tile=5), m.calibration_read(f1, tile=6)
        check("blocks: reading a block gives its multiplier and the finer row around it", mid["settings"] == {"extrusion_multiplier": "1.05"}
              and mid["fine_test"] == {"kind": "flow_blocks", "start": 1, "end": 9, "step": 2} and "pressure advance" in mid["note"] and "repeat" not in mid, mid)
        check("blocks: best at the end = next range, never beyond 20 %", edge["repeat"] and edge["next_test"] == {"start": 10, "end": 20.0, "step": 5} and "fine_test" not in edge, edge)
        check("blocks: the preset's block is no end of the range and changes nothing", same["settings"] == {"extrusion_multiplier": "1.01"} and "repeat" not in same
              and same["best"].get("reference") is True and "already has" in same["note"] and "pressure advance" not in same["note"]
              and same["fine_test"] == {"kind": "flow_blocks", "start": -3, "end": 5, "step": 2}, same)
        one = m.calibration_read(f1, tile=3)
        check("blocks: the middle block is a multiplier of 1.0", one["settings"] == {"extrusion_multiplier": "1"} and "pressure advance" not in one["note"], one)
        r2 = m.calibration_build("blocks", **{k: v for k, v in mid["fine_test"].items() if k != "kind"})
        fine = m.calibration_read(r2["file"], tile=3)
        check("blocks: the finer row around 1.05, the preset's value stays the last block", [s["extrusion_multiplier"] for s in r2["steps"]] == [1.01, 1.03, 1.05, 1.07, 1.09, 1.01]
              and [s["value"] for s in r2["steps"]] == [1, 3, 5, 7, 9, 1.0] and fine["settings"] == {"extrusion_multiplier": "1.05"} and "fine_test" not in fine,
              (r2.get("steps"), fine))
        r3 = m.calibration_build("flow_blocks", step=2, step_height=6)
        check("blocks: own step around 1.0, own thickness", [s["extrusion_multiplier"] for s in r3["steps"]] == [0.96, 0.98, 1.0, 1.02, 1.04, 1.01] and r3["block_mm"] == 6
              and r3["reference_block"] == 6, r3.get("steps"))
        for name, kw, want in (("more blocks than places", {"start": -15, "end": 10, "step": 5}, "5 fit beside"), ("too thick", {"step_height": 12}, "4-10 mm"),
                               ("beyond 20 %", {"start": 5, "end": 25, "step": 5}, "within -20 to 20")):
            try:
                m.calibration_build("flow_blocks", **kw)
                check(f"blocks: {name} = refused", False)
            except ValueError as e:
                check(f"blocks: {name} = refused", want in str(e), e)
        base["extruder_clearance_height"] = "6"
        try:
            m.calibration_build("flow_blocks")
            check("blocks: taller than the gantry clearance = refused", False)
        except ValueError as e:
            check("blocks: taller than the gantry clearance = refused", "clearance height" in str(e), e)
        base["extruder_clearance_height"] = "33"
        __import__("time").sleep(1.1)  # file names carry the second
        n0 = len(list(m.CALIB_DIR.glob("*.gcode")))
        seen["mixed"] = True
        bad = m.calibration_build("flow_blocks")
        seen["mixed"], seen["raft"] = False, False
        bad2 = m.calibration_build("flow_blocks")
        seen["raft"], seen["drift"] = True, {"min_fan_speed": "60"}
        bad3 = m.calibration_build("flow_blocks")
        seen["drift"] = {}
        check("blocks: a file whose filament settings differ from the preset is not kept", bad3["ok"] is False and bad3["filament_settings"]["changed"] == {"min_fan_speed": ["80", "60"]}
              and len(list(m.CALIB_DIR.glob("*.gcode"))) == n0, bad3)
        check("blocks: a file that is not sequential, or has no raft, is not kept", bad["ok"] is False and bad2["ok"] is False and "self-check" in bad["error"]
              and len(list(m.CALIB_DIR.glob("*.gcode"))) == n0, (bad.get("error"), bad2.get("error")))
        seen["mixed"], seen["raft"], seen["drift"] = False, True, {}
        rt = m.calibration_build("flow_tiles")
        check("tiles: the note names a fullest tile above the filament's flow limit", rt["ok"] and len(rt["steps"]) == 7 and all(s["ok"] for s in rt["steps"])
              and "(1.071)" in rt["flow_note"] and "21.4 mm3/s" in rt["flow_note"] and "limit of 20" in rt["flow_note"], rt)
        check("blocks: they answer the flow step of the guided calibration, tiles stay the default", m.calib_test_kinds("flow") == {"flow_tiles", "flow_blocks", "flow"}
              and m.calib_test_kinds("flow_fine") == {"flow_tiles", "flow_blocks", "flow"} and m.calib_test_kinds("temperature") == {"temperature"}
              and m.CALIB_KIND["flow"] == "flow_tiles" and "touch alone" in m.CALIB_READ["flow_blocks"] and "notches rounded" in m.CALIB_READ["flow_blocks"]
              and "LOOK first" in r["read"], m.calib_test_kinds("flow"))
    finally:
        (m.CALIB_DIR, m.slice_file, m.write_plate_3mf, m.ini_profile, m._force_ini, m.read_config_file, m.prusalink_get, m.default_config) = keep


def offline_v273():
    """v2.7.3, step 1: the filament preset comes first. A new preset from a base filament and the values of a data
    sheet is version 0.1.0 (blank copy 0.0.1); a range keeps the base's value when it lies inside, else takes the
    nearest limit, and the first layer stays inside the range; plan first, nothing overwritten, what was given is kept."""
    import json, os, tempfile
    d = tempfile.mkdtemp()
    for sub_ in ("vendor", "filament"):
        os.makedirs(os.path.join(d, sub_))
    open(os.path.join(d, "vendor", "PrusaResearch.ini"), "w").write(
        "[vendor]\nname = Prusa Research\n\n[filament:Generic PLA @COREONE HF0.6]\nfilament_type = PLA\ntemperature = 210\n"
        "first_layer_temperature = 215\nbed_temperature = 60\nfirst_layer_bed_temperature = 60\nfilament_density = 1.24\n"
        "filament_max_volumetric_speed = 15\nfilament_notes = \"base note\"\n")
    val, m.validate_ini = m.validate_ini, lambda p, e=None, **k: {"ok": True}
    old_dir, m.PRESET_DIR = m.PRESET_DIR, m.Path(d) / "records"
    try:
        sheet = {"nozzle_min": 215, "nozzle_max": 230, "bed_min": 50, "bed_max": 60, "density": 1.25, "drying": "4 h at  50 deg C", "type": "PLA"}
        kw = dict(data=sheet, vendor="Maker", colour="Signal White", source="TDS 2026", base_dir=d)
        p = m.calibration_preset("Maker ePLA White", "generic pla @coreone hf0.6", **kw)
        ch = {k: v["new"] for k, v in p["changes"].items()}
        check("preset first: plan only, base value kept inside the range, nearest limit outside, first layer keeps its distance, nothing written",
              p["needs_confirmation"] and p["version"] == "0.1.0" and ch["temperature"] == "215" and ch["first_layer_temperature"] == "220"
              and "bed_temperature" not in ch and "first_layer_bed_temperature" not in ch and ch["filament_density"] == "1.25" and ch["filament_vendor"] == "Maker"
              and p["ranges"] == {"temperature": [215.0, 230.0], "bed_temperature": [50.0, 60.0]} and "warnings" not in p
              and not os.listdir(os.path.join(d, "filament")) and not m.PRESET_DIR.exists(), p)
        r = m.calibration_preset("Maker ePLA White", "Generic PLA @COREONE HF0.6", confirm=True, **kw)
        cfg = m.full_filament("Maker ePLA White", m.Path(d))[0]
        notes = m.notes_plain(cfg)
        rec = json.load(open(r["record"], encoding="utf-8"))
        check("preset first: version 0.1.0 with the data sheet in the notes, base note kept, record written", r["ok"] and cfg["temperature"] == "215"
              and cfg["bed_temperature"] == "60" and notes.startswith("base note\nCalibration: DataSheet Calibrated\nSliceMate preset v0.1.0, ")
              and "data sheet (TDS 2026): nozzle 215-230 deg C (set 215, the base has 210, first layer 220); bed 50-60 deg C (base value 60 kept); density 1.25 g/cm3; "
                  "drying: 4 h at 50 deg C; colour Signal White" in notes
              and [v["version"] for v in m.preset_versions(notes)] == ["0.1.0"] and rec["ranges"]["temperature"] == [215.0, 230.0]
              and rec["data"] == sheet and rec["versions"][0]["version"] == "0.1.0" and cfg["inherits"] == "Generic PLA @COREONE HF0.6", (notes, rec))
        b = m.calibration_preset("Blank", "Generic PLA @COREONE HF0.6", colour="#a0b0c0", confirm=True, base_dir=d)
        cfg = m.full_filament("Blank", m.Path(d))[0]
        check("preset first: without data a blank copy, version 0.0.1, a colour code is the preview colour", b["version"] == "0.0.1"
              and m.preset_versions(m.notes_plain(cfg))[-1]["text"] == "copy of 'Generic PLA @COREONE HF0.6', no data yet"
              and cfg["filament_colour"] == "#A0B0C0" and cfg["temperature"] == "210", (b, cfg.get("filament_notes")))
        n = m.calibration_preset("Narrow", "Generic PLA @COREONE HF0.6", {"nozzle_min": 211, "nozzle_max": 213, "bed": 65, "type": "PETG",
                                 "settings": {"filament_retract_length": "0.7"}}, base_dir=d)
        ch = {k: v["new"] for k, v in n["changes"].items()}
        check("preset first: values stay inside the range, one value is taken as it is, another type is pointed out", ch["temperature"] == "211"
              and ch["first_layer_temperature"] == "213" and ch["bed_temperature"] == "65" and ch["first_layer_bed_temperature"] == "65"
              and ch["filament_retract_length"] == "0.7" and "PETG" in n["warnings"][0] and "bed 65 deg C" in n["version_line"]
              and "nozzle 211-213 deg C (set 211, the base has 210, first layer 213)" in n["version_line"], n)
        c = m.calibration_preset("Maker ePLA Black", "Maker ePLA White", colour="black", confirm=True, base_dir=d)
        vs = m.preset_versions(m.notes_plain(m.full_filament("Maker ePLA Black", m.Path(d))[0]))
        check("preset first: a copy of a versioned preset starts at 0.1.0 again and says where its values come from", c["version"] == "0.1.0"
              and [v["version"] for v in vs] == ["0.1.0", "0.1.0"] and vs[-1]["text"].startswith("copy of 'Maker ePLA White' at v0.1.0, its values are taken over")
              and vs[-1]["text"].endswith("colour black") and c["ranges"] == {"temperature": [215.0, 230.0], "bed_temperature": [50.0, 60.0]}
              and m.preset_record("MAKER EPLA BLACK")["ranges"]["temperature"] == [215.0, 230.0] and m.preset_record("nothing") == {}, (vs, c))
        errs = 0
        for bad in ({"nozzle_min": 230, "nozzle_max": 200}, {"nozzle": 999}, {"melting": 180}, {"density": "heavy"}):
            try:
                m.calibration_preset("Bad", "Generic PLA @COREONE HF0.6", bad, confirm=True, base_dir=d)
            except ValueError:
                errs += 1
        again = 0
        try:
            m.calibration_preset("maker epla white", "Generic PLA @COREONE HF0.6", sheet, confirm=True, base_dir=d)
        except ValueError:
            again = 1
        wrong = m.calibration_preset("Bad", "Generic PLA @COREONE HF0.6", {"settings": {"fill_density": "20%"}}, confirm=True, base_dir=d)
        check("preset first: wrong ranges, unknown fields, bad values, an existing name: nothing written", errs == 4 and again == 1 and not wrong["ok"]
              and sorted(os.listdir(os.path.join(d, "filament"))) == ["Blank.ini", "Maker ePLA Black.ini", "Maker ePLA White.ini"]
              and sorted(os.listdir(m.PRESET_DIR)) == ["Blank.json", "Maker ePLA Black.json", "Maker ePLA White.json"], (errs, again, wrong))
    finally:
        m.validate_ini, m.PRESET_DIR = val, old_dir


def offline_v273_session():
    """v2.7.3, step 2: the calibration of a preset made by calibration_preset slices every test with the printer and
    print preset selected in PrusaSlicer and its own filament preset as it is saved at that moment."""
    import os, tempfile
    d = m.Path(tempfile.mkdtemp())
    ap = d / "PrusaSlicer"
    for sub_ in ("vendor", "filament", "print", "printer"):
        (ap / sub_).mkdir(parents=True)
    ini = "[presets]\nprint = 0.20 FAST @X\nfilament = Other\nprinter = %s\n"
    (ap / "PrusaSlicer.ini").write_text(ini % "Printer X HF0.6")
    (ap / "vendor" / "V.ini").write_text(
        "[print:0.20 FAST @X]\nlayer_height = 0.2\nperimeters = 3\n"
        "[printer:Printer X HF0.6]\nbed_shape = 0x0,250x0,250x220,0x220\nnozzle_diameter = 0.6\nnozzle_high_flow = 1\n"
        "[printer:Printer X 0.4]\nbed_shape = 0x0,250x0,250x220,0x220\nnozzle_diameter = 0.4\nnozzle_high_flow = 0\n"
        "[filament:Other]\nfilament_type = PETG\ntemperature = 250\n"
        "[filament:Generic PLA @X HF0.6]\nfilament_type = PLA\ntemperature = 215\nfirst_layer_temperature = 220\nfilament_max_volumetric_speed = 15\n"
        "extrusion_multiplier = 1\ncompatible_printers_condition = nozzle_diameter[0]==0.6 and nozzle_high_flow[0]\n")
    (ap / "filament" / "Plain.ini").write_text("filament_type = PLA\ntemperature = 205\nfilament_notes = \"mine\"\ninherits = \n")
    keep = (m.CALIB_DIR, m.PRESET_DIR, m.calibration_build, m.validate_ini, m.find_prusaslicer_console, os.environ.get("APPDATA"))
    calls = []

    def fake(kind, start=None, end=None, step=None, config=None, found=None, **kw):
        c = m.read_config_file(config)[0]
        calls.append({"kind": kind, "temperature": c.get("temperature"), "filament": c.get("filament_settings_id"), "printer": c.get("printer_settings_id"),
                      "perimeters": c.get("perimeters"), "nozzle": c.get("nozzle_diameter"), "range": (start, end)})
        return {"ok": True, "file": str(m.CALIB_DIR / f"{kind}_{len(calls)}.gcode")}
    try:
        os.environ["APPDATA"] = str(d)
        m.CALIB_DIR, m.PRESET_DIR = d / "calibration", d / "calibration" / "presets"
        m.calibration_build, m.validate_ini, m.find_prusaslicer_console = fake, (lambda p, e=None, **k: {"ok": True}), (lambda: None)
        r = m.calibration_preset("Maker PLA", "Generic PLA @X HF0.6", {"nozzle_min": 200, "nozzle_max": 230}, confirm=True)
        check("preset first: every preset of the user's own counts, system presets do not, the answer names the next call", "calibration_cycle(action='start', filament='Maker PLA')" in r["next"]
              and m.preset_first("maker pla") == {"name": "Maker PLA", "version": "0.1.0", "file": str(ap / "filament" / "Maker PLA.ini"), "lines": True}
              and m.preset_first("Plain") == {"name": "Plain", "version": "0.1.0", "file": str(ap / "filament" / "Plain.ini"), "lines": False} and m.preset_first("Generic PLA @X HF0.6") is None and m.preset_first("Nothing") is None
              and m.preset_first() is None, r)
        s = m.calib_session_start("quick", None, "maker pla")
        v = m.calib_view(s)
        check("preset first: the session works from the presets, with its own filament preset instead of the selected one", s.get("preset_first") is True
              and s["filament"] == "Maker PLA" and s["nozzle_mm"] == 0.6 and s["high_flow"] is True and s["preset_version"] == "0.1.0"
              and s["presets"] == {"printer": "Printer X HF0.6", "filament": "Maker PLA", "print": "0.20 FAST @X"}
              and v["preset_first"]["printer"] == "Printer X HF0.6" and v["preset_first"]["version"] == "0.1.0" and "preset_warning" not in v
              and m.read_config_file(s["config"])[0]["temperature"] == "215", (s, v))
        b1 = m.calib_session_build(s)
        f = ap / "filament" / "Maker PLA.ini"
        f.write_text(f.read_text(encoding="utf-8").replace("\ntemperature = 215\n", "\ntemperature = 225\n"), encoding="utf-8")
        os.utime(f, (time.time() + 5, time.time() + 5))
        b2 = m.calib_session_build(s, "temperature", start=240, end=210)
        check("preset first: every test is sliced with the filament preset as it is saved at that moment", b1["ok"] and b2["ok"]
              and b1["sliced_with"]["filament"] == "Maker PLA" and [c["temperature"] for c in calls] == ["215", "225"]
              and calls[0] == {"kind": "temperature", "temperature": "215", "filament": "Maker PLA", "printer": "Printer X HF0.6", "perimeters": "3", "nozzle": "0.6",
                               "range": (230.0, 200.0)}, (b1, calls))
        check("preset first: the temperature test covers the range of the data sheet, a range that is asked for wins", "200-230 deg C" in b1["range_note"]
              and calls[1]["range"] == (240, 210) and "range_note" not in b2, (b1, b2, calls))
        (ap / "PrusaSlicer.ini").write_text(ini % "Printer X 0.4")
        os.utime(ap / "PrusaSlicer.ini", (time.time() + 9, time.time() + 9))
        b3 = m.calib_session_build(s, "temperature")
        (ap / "PrusaSlicer.ini").write_text(ini % "Printer X HF0.6")
        f.rename(f.with_suffix(".gone"))
        b4 = m.calib_session_build(s, "temperature")
        check("preset first: another nozzle selected in PrusaSlicer or a preset that is gone stops the test", not b3["ok"] and "0.4 mm nozzle" in b3["error"]
              and "0.6 mm high flow" in b3["error"] and not b4["ok"] and "not in PrusaSlicer's folder" in b4["error"] and len(calls) == 2, (b3, b4))
        note = m.preset_nozzle_note({"compatible_printers_condition": "printer_model=~/X/ and nozzle_diameter[0]==0.4 and ! nozzle_high_flow[0]"}, 0.6, True)
        check("preset first: a filament preset made for another nozzle is pointed out, a fitting or silent condition is not", "0.4 mm standard flow nozzle" in note
              and "0.6 mm high flow" in note and m.preset_nozzle_note({"compatible_printers_condition": "nozzle_diameter[0]==0.6 and nozzle_high_flow[0]"}, 0.6, True) is None
              and m.preset_nozzle_note({}, 0.6, True) is None and m.preset_nozzle_note({"compatible_printers_condition": "nozzle_diameter[0]>=0.6"}, 0.4, None) is None, note)
    finally:
        m.CALIB_DIR, m.PRESET_DIR, m.calibration_build, m.validate_ini, m.find_prusaslicer_console = keep[:5]
        if keep[5] is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = keep[5]


def offline_v273_update():
    """v2.7.3, steps 3 to 5: every result of a preset-first calibration is written into its filament preset (new
    version, old file kept), not while PrusaSlicer is open; the finish checks a control print and makes the preset
    version 1.0.0 without creating another one; a later change gives 1.0.1; the pre-print check names an unfinished preset."""
    import json, os, tempfile
    d = m.Path(tempfile.mkdtemp())
    ap = d / "PrusaSlicer"
    for sub_ in ("vendor", "filament", "print", "printer"):
        (ap / sub_).mkdir(parents=True)
    (ap / "PrusaSlicer.ini").write_text("[presets]\nprint = 0.20 FAST @X\nfilament = Other\nprinter = Printer X HF0.6\n")
    (ap / "vendor" / "V.ini").write_text(
        "[print:0.20 FAST @X]\nlayer_height = 0.2\nperimeters = 3\n"
        "[printer:Printer X HF0.6]\nbed_shape = 0x0,250x0,250x220,0x220\nnozzle_diameter = 0.6\nnozzle_high_flow = 1\n"
        "[filament:Other]\nfilament_type = PETG\ntemperature = 250\n"
        "[filament:Generic PLA @X HF0.6]\nfilament_type = PLA\ntemperature = 215\nfirst_layer_temperature = 220\nfilament_max_volumetric_speed = 15\n"
        "extrusion_multiplier = 1\nstart_filament_gcode = \"M900 K0\"\n")
    (ap / "filament" / "Plain.ini").write_text("filament_type = PLA\ntemperature = 205\nfilament_notes = \"mine\"\ninherits = \n")
    keep = (m.CALIB_DIR, m.PRESET_DIR, m.PRESET_VERSIONS_DIR, m.calibration_build, m.validate_ini, m.find_prusaslicer_console, m.slicer_open, m.calib_control,
            m.CALIB_KIND, os.environ.get("APPDATA"))
    state, built, controls = {"open": False}, [], []

    def fake(kind, start=None, end=None, step=None, config=None, found=None, **kw):
        c = m.read_config_file(config)[0]
        built.append({"kind": kind, "temperature": c.get("temperature"), "flow": c.get("filament_max_volumetric_speed"), "found": dict(found or {})})
        f = m.CALIB_DIR / f"{kind}_{len(built)}.gcode"
        vals = {"temperature": [230, 225, 220, 215], "max_flow": [15, 20, 25, 30]}.get(kind) or m._steps(0, 0.06, 0.005, kind)
        steps = [{"value": v, "z_from": 4 + 5 * i, "z_to": 9 + 5 * i} for i, v in enumerate(vals)]
        m.CALIB_DIR.mkdir(parents=True, exist_ok=True)
        m.Path(str(f) + ".json").write_text(json.dumps({"kind": kind, "filament": "Maker PLA", "nozzle_mm": 0.6, "steps": steps}))
        return {"ok": True, "file": str(f)}

    def control(s, preset, values):
        controls.append((preset.get("temperature"), dict(values)))
        return {"ok": True, "control_print": "control.gcode", "control_values": dict(values)}
    preset = lambda: m.full_filament("Maker PLA", ap)[0]
    lines = lambda: m.preset_versions(m.notes_plain(preset()))
    try:
        os.environ["APPDATA"] = str(d)
        m.CALIB_DIR, m.PRESET_DIR, m.PRESET_VERSIONS_DIR = d / "calibration", d / "calibration" / "presets", d / "calibration" / "presets" / "versions"
        m.calibration_build, m.find_prusaslicer_console, m.slicer_open, m.calib_control = fake, (lambda: None), (lambda: state["open"]), control
        m.validate_ini = lambda p, e=None, **k: {"ok": "temperature = 299" not in open(p, encoding="utf-8").read()}
        m.CALIB_KIND = {"pressure_advance_fine": "pressure_advance", "flow": "flow_tiles", "flow_fine": "flow_tiles"}  # tower readings (heights)
        m.calibration_preset("Maker PLA", "Generic PLA @X HF0.6", {"nozzle_min": 200, "nozzle_max": 230}, confirm=True)
        s = m.calib_session_start("standard", None, "Maker PLA")
        m.calib_session_build(s)
        r1 = m.calib_session_read(s, 12)  # second step of the tower: 225 deg C
        up, kept = r1["preset_update"], sorted(m.PRESET_VERSIONS_DIR.glob("*.ini"))
        check("preset update: a result goes into the preset as the next version, first layer keeps its distance, old file kept", r1["stored"] and up["ok"]
              and up["version"] == "0.1.1" and up["version_before"] == "0.1.0" and preset()["temperature"] == "225" and preset()["first_layer_temperature"] == "230"
              and len(kept) == 1 and "_v0.1.0_" in kept[0].name and "\ntemperature = 215\n" in kept[0].read_text(encoding="utf-8")
              and [v["version"] for v in lines()] == ["0.1.0", "0.1.1"] and lines()[-1]["text"] == "temperature test: temperature 225, first layer 230"
              and [v["version"] for v in m.preset_record("Maker PLA")["versions"]] == ["0.1.0", "0.1.1"] and s["preset_version"] == "0.1.1"
              and preset()["inherits"] == "Generic PLA @X HF0.6", (up, lines()))
        check("status: DataSheet becomes Partly with the first result", m.calib_status_get(m.notes_plain(preset())) == "Partly"
              and m.notes_plain(preset()).count("Calibration: ") == 1, preset().get("filament_notes"))
        state["open"] = True
        b_open = m.calib_session_build(s)  # nothing to write: an open PrusaSlicer does not stand in the way of a test
        r2 = m.calib_session_read(s, 12)
        flow = s["results"]["max_flow"]["values"]["filament_max_volumetric_speed"]
        v = m.calib_view(s)
        b_wait = m.calib_session_build(s)
        check("preset update: not while PrusaSlicer is open; the result stays in the calibration and the next test waits", b_open["ok"] and r2["stored"]
              and not r2["preset_update"]["ok"] and r2["preset_update"]["close_prusaslicer"] and preset()["filament_max_volumetric_speed"] == "15"
              and "PrusaSlicer is open" in v["preset_pending"] and not b_wait["ok"] and b_wait["close_prusaslicer"] and "PrusaSlicer is open" in b_wait["error"]
              and len(built) == 2 and len(list(m.PRESET_VERSIONS_DIR.glob("*.ini"))) == 1, (r2, v, b_wait))
        state["open"] = False
        b3 = m.calib_session_build(s)
        check("preset update: after PrusaSlicer is closed the preset gets the result before the next test is sliced", b3["ok"] and flow != 15
              and preset()["filament_max_volumetric_speed"] == f"{flow:g}" and built[-1]["flow"] == f"{flow:g}" and built[-1]["temperature"] == "225"
              and lines()[-1]["version"] == "0.1.2" and lines()[-1]["text"].startswith("results so far: max volumetric speed") and "preset_pending" not in m.calib_view(s), (b3, lines()))
        r3 = m.calib_session_read(s, 12)
        pa = s["results"]["pressure_advance"]["values"]["pressure_advance"]
        now = m.active_pressure_advance("preset.ini", {**preset(), "nozzle_diameter": "0.6", "nozzle_high_flow": "1"})
        again = m.calib_preset_sync(s, "nothing new")
        check("preset update: pressure advance becomes one line of the start G-code for this nozzle; nothing new = nothing written", r3["preset_update"]["ok"]
              and r3["preset_update"]["version"] == "0.1.3" and now == pa and preset()["start_filament_gcode"].startswith('"M900 K0')
              and "pressure advance" in lines()[-1]["text"] and "0.6 mm high flow nozzle" in lines()[-1]["text"]
              and again == {"ok": True, "version": "0.1.3", "changes": {}, "note": "the preset already has the results"} and len(lines()) == 4, (r3, now, pa))
        f1 = m.calibration_finish()
        named = 0
        try:
            m.calibration_finish(name="Other name")
        except ValueError:
            named = 1
        m.calib_session_skip(s, "flow")
        f2 = m.calibration_finish()
        files = sorted(os.listdir(ap / "filament"))
        f3 = m.calibration_finish(confirm=True)
        s = m.calib_sessions()[0]
        f4 = m.calibration_finish()
        check("preset finish: every step must be done or left out; plan first; the control print is checked; the preset itself becomes 1.0.0", not f1["ok"]
              and "flow (open)" in f1["error"] and f1["version"] == {"now": "0.1.3", "after": "1.0.0"} and named == 1 and f2["ok"] and f2["needs_confirmation"]
              and lines()[-1]["version"] == "1.0.0" and f3["ok"] and f3["version"] == "1.0.0" and f3["control_print"] == "control.gcode"
              and controls == [("225", {"temperature": 225.0, "filament_max_volumetric_speed": flow, "pressure_advance": pa})]
              and lines()[-1]["text"].startswith("calibrated (level standard, 0.6 mm high flow nozzle, control print checked): temperature 225, max volumetric speed")
              and lines()[-1]["text"].endswith("; left out: flow") and sorted(os.listdir(ap / "filament")) == files == ["Maker PLA.ini", "Plain.ini"]
              and s["preset"] == "Maker PLA" and s["preset_final"] == "1.0.0" and "already" in f4["note"] and "needs_confirmation" not in f4
              and m.preset_final("1.0.0") and m.preset_final("1.1.0") and not m.preset_final("0.1.3") and not m.preset_final("1.0.1"), (f1, f2, f3, f4))
        check("status: the finish makes it Fully", m.calib_status_get(m.notes_plain(preset())) == "Fully" and m.notes_plain(preset()).count("Calibration: ") == 1,
              preset().get("filament_notes"))
        gcode = d / "part.gcode"
        test_file = d / "test.gcode"
        m.Path(str(test_file) + ".json").write_text("{}")
        ready = m.preset_calibration_note("Maker PLA", gcode)
        m.calib_session_build(s, "temperature")
        r5 = m.calib_session_read(s, 17, test="temperature")  # third step: 220 deg C
        f5 = m.calibration_finish()
        note = m.preset_calibration_note("maker pla", gcode)
        check("preset update: a change after the finish gives 1.0.1, later results are outdated, and the finish asks for them again", r5["preset_update"]["version"] == "1.0.1"
              and preset()["temperature"] == "220" and preset()["first_layer_temperature"] == "225" and "max_flow" in r5["outdated"]
              and "now outdated, test again: max_flow, pressure_advance" in lines()[-1]["text"] and not f5["ok"] and "max_flow (outdated)" in f5["error"]
              and f5["version"] == {"now": "1.0.1", "after": "1.1.0"} and m.preset_next_version([{"version": "0.0.1"}]) == "0.1.1"
              and m.preset_next_version([], True) == "1.0.0" and m.preset_next_version([{"version": "1.1.4"}], True) == "1.2.0", (r5, f5, lines()[-1]))
        check("pre-print check: a preset whose calibration is not finished is named, a finished one, a test print and other presets are not", ready is None
              and "version 1.0.1" in note and "Maker PLA" in note and m.preset_calibration_note("Maker PLA", test_file) is None
              and m.preset_calibration_note("Plain", gcode) is None and m.preset_calibration_note("", gcode) is None, (ready, note))
        before, n_kept = (ap / "filament" / "Maker PLA.ini").read_bytes(), len(list(m.PRESET_VERSIONS_DIR.glob("*.ini")))
        plain = 0
        try:
            m.filament_preset_update("Generic PLA @X HF0.6", {"temperature": "210"}, "x")
        except ValueError:
            plain = 1
        bad = m.filament_preset_update("Maker PLA", {"temperature": "hot", "fill_density": "20%"}, "x")
        rej = m.filament_preset_update("Maker PLA", {"temperature": "299"}, "x")
        check("preset update: system presets are never changed; bad values and a preset PrusaSlicer refuses change nothing", plain == 1 and len(bad["errors"]) == 2
              and not rej["ok"] and "did not accept" in rej["error"] and (ap / "filament" / "Maker PLA.ini").read_bytes() == before
              and (ap / "filament" / "Plain.ini").read_text() == "filament_type = PLA\ntemperature = 205\nfilament_notes = \"mine\"\ninherits = \n"
              and len(list(m.PRESET_VERSIONS_DIR.glob("*.ini"))) == n_kept, (plain, bad, rej))
        # v2.8.0: a preset SliceMate did not make is calibrated as it is.
        pf = ap / "filament" / "Plain.ini"
        full = lambda t: "filament_type = PLA\ntemperature = 205\nfirst_layer_temperature = 210\nfilament_max_volumetric_speed = 15\nextrusion_multiplier = 1\n" \
                         f"filament_notes = \"mine\\n{t}more\"\ninherits = \n"
        note = lambda: m.notes_plain(m.full_filament("Plain", ap)[0])
        pf.write_text(full(""))
        ps = m.calib_session_start("temperature", None, "Plain")
        m.calib_session_build(ps)
        up = m.calib_session_read(ps, 12)["preset_update"]
        n1 = note()
        fin = m.calibration_finish(confirm=True, filament="Plain")
        check("existing preset: a preset without a version line gets every result itself, first line 0.1.1, notes kept, no new file", ps["preset_first"] and up["ok"]
              and up["version"] == "0.1.1" and "temperature = 225\n" in pf.read_text() and n1.startswith("mine\nCalibration: Partly Calibrated (0.6 mm HF nozzle, ")
              and "\nmore\nSliceMate preset v0.1.1, " in n1 and fin["ok"] and fin["version"] == "1.0.0" and m.calib_status_get(note()) == "Partly"
              and sorted(os.listdir(ap / "filament")) == ["Maker PLA.ini", "Plain.ini"], (up, n1, fin))
        pf.write_text(full("Calibration: Fully Calibrated (0.4 mm HF nozzle, 2026-12-01)\\n"))
        ps = m.calib_session_start("temperature", None, "Plain", restart=True)
        warn = m.calib_view(ps).get("preset_warning", "")
        m.calib_session_build(ps)
        up = m.calib_session_read(ps, 17)["preset_update"]
        check("existing preset: 'Fully' counts as 1.0.0 and stays after one repeated test; a calibration for another nozzle is pointed out", up["version"] == "1.0.1"
              and "Fully Calibrated (0.4 mm HF nozzle, 2026-12-01)" in note() and "0.4 mm high flow nozzle" in warn and "copy" in warn, (up, warn, note()))
    finally:
        (m.CALIB_DIR, m.PRESET_DIR, m.PRESET_VERSIONS_DIR, m.calibration_build, m.validate_ini, m.find_prusaslicer_console, m.slicer_open, m.calib_control,
         m.CALIB_KIND) = keep[:9]
        if keep[9] is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = keep[9]


def offline_v275():
    """v2.7.5: print inspection with a simulated model: picture parts, alarm rule, end, start conditions."""
    import json, tempfile
    d = m.Path(tempfile.mkdtemp())
    keep = (m.USER_INI_FILE, m.INSPECT_MODEL, m.WATCH_DIR)
    try:
        m.USER_INI_FILE, m.INSPECT_MODEL, m.WATCH_DIR = d / "slicemate.ini", d / "none.onnx", d / "watch"
        p = m.inspect_parts(1920, 1080)
        seen = lambda x, y: any(a + 40 <= x <= c - 40 and b + 40 <= y <= e - 40 for a, b, c, e in p)
        check("inspection: the parts are square, inside the picture, overlap and cover it, a small picture is one part",
              all(c - a == e - b == 640 and a >= 0 and b >= 0 and c <= 1920 and e <= 1080 for a, b, c, e in p) and 20 <= len(p) == len(set(p)) <= 24
              and all(seen(x, y) for x in range(40, 1881, 20) for y in range(40, 1041, 20)) and m.inspect_parts(640, 480) == [(0, 0, 640, 480)], p)

        def run(name, scores, states=None, step=10, load=None, chunk=1):
            """Judge pictures with the given scores; one picture (chunk) appears per round."""
            f = d / name
            f.mkdir()
            clock, shown, marked, n = [1000.0], [], [], [0]
            (f / "state.json").write_text(json.dumps({"running": True, "heartbeat": time.time() + 999}))

            def sleep(x):
                clock[0] += step
                with open(f / "frames.jsonl", "a") as out:
                    for _ in range(chunk):
                        if n[0] < len(scores):
                            out.write(json.dumps({"frame": f"{n[0]}", "time": "x", "z_mm": n[0] / 5, "state": states[n[0]] if states else "PRINTING"}) + "\n")
                            n[0] += 1
                        else:
                            (f / "state.json").write_text(json.dumps({"running": False}))

            def score(path):
                v = scores[int(path.name)]
                if v is None:
                    raise OSError("damaged")
                return v, [1, 2, 3, 4]
            st = m.inspect_loop(f, load or (lambda: (score, "test card")), lambda a, b, p: shown.append((a, b, p.name)) or {"windows": True, "phone": "off"}, lambda a, b, c: marked.append((a.name, b.name, c)), lambda: clock[0], sleep)
            return st, shown, marked, f
        ok, no, _, f = run("good", [0.1, 0.5, 0.1, 0.1, 0.4, 0.1, 0.1, 0.1])
        bad, told, marked, f2 = run("bad", [0.1, 0.4, None, 0.1, 0.5, 0.6, 0.6, 0.6])
        check("inspection: single bad pictures are no alarm, 3 of 5 are; one notification with the marked picture, damaged pictures are skipped",
              not ok["alarms"] and not no and ok["pictures"] == 8 and ok["highest"] == 0.5 and ok["ended"] == "watcher ended" and not ok["running"]
              and len(bad["alarms"]) == len(told) == 1 and marked == [("5", "alarm_01.jpg", [1, 2, 3, 4])] and bad["alarms"][0]["z_mm"] == 1.0 and bad["skipped"] == 1
              and bad["alarms"][0]["told"]["windows"] is True and bad["alarms"][0]["level"] == 0.4 and bad["alarms"][0]["frame"] == "5" and told[0][2] == "alarm_01.jpg" and "Nothing was stopped" in told[0][1] and len((f2 / "inspect.jsonl").read_text().splitlines()) == 7
              and json.loads((f2 / "inspect.json").read_text())["alarms"] == bad["alarms"], (ok, bad, told, marked))
        long, told, _, _ = run("long", [0.6] * 100)
        warm, _, _, _ = run("states", [0.6] * 10, ["PRINTING", "PRINTING"] + ["PAUSED"] * 6 + ["PRINTING"] * 2)
        slow, _, _, _ = run("slow", [0.1] * 60, chunk=20)
        check("inspection: the alarm repeats only every 10 minutes, pictures outside printing do not count, a backlog is skipped",
              len(long["alarms"]) == 2 and not warm["alarms"] and warm["pictures"] == 4 and slow["pictures"] == 15 and slow["skipped"] == 45, (long["alarms"], warm, slow))

        def broken():
            raise RuntimeError("no driver")
        err, _, _, f3 = run("err", [], load=broken)
        a = m.inspect_start(f3, 0)
        m.USER_INI_FILE.write_text("[inspect]\nuse = OFF\nlimit = 0,3\n")
        b = m.inspect_start(f3, 0)
        lim = run("lim", [0.25] * 6)[0]
        (f3 / "inspect.json").write_text(json.dumps({"running": True, "heartbeat": time.time() - 999, "pictures": 3}))
        dead = m.inspect_state(f3)
        check("inspection: a model error is reported, no model or 'off' = not started, own limit, a dead inspection is recognised",
              "no driver" in err["ended"] and not err["running"] and "no model" in a and "switched off" in b and lim["limit"] == 0.3 and not lim["alarms"]
              and dead["running"] is False and "without a word" in dead["ended"] and "heartbeat" not in dead and m.inspect_state(d / "nothing") is None, (err, a, b, lim, dead))
    finally:
        m.USER_INI_FILE, m.INSPECT_MODEL, m.WATCH_DIR = keep


def offline_v2811():
    """v2.8.11: checks before a calibration, outdated previews, visible faces, purpose, tips, small tool set."""
    import asyncio, json, tempfile
    from pathlib import Path
    keep = (m.USER_INI_FILE, m.DATA_DIR, m.open_project, dict(m.PREVIEWS))
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        m.USER_INI_FILE, m.DATA_DIR = t / "slicemate.ini", t
        try:
            a = m.calib_before("temperature", [])
            b = m.calib_before("first_layer", [])
            d = t / "run"
            d.mkdir()
            (d / "inspect.json").write_text(json.dumps({"warp": {"alarms": [{"corner": "front left", "lift_mm": 0.4}]}}))
            c = m.calib_before("max_flow", [(d, {"print": {"state": "STOPPED"}})])
            check("before a calibration: dry and clean first, more for tests on the bed, the last print is named", len(a) == 2 and len(b) == 4 and "front left" in c[0]["found"], (a, b, c))

            class Fake(m.Slicer):
                def __init__(self):
                    self.v = {"perimeters": "2", "fill_density": "20%"}

                def plan_batch(self, settings):
                    return list(settings), []

                def get(self, key, tab=None):
                    return {"key": key, "value": self.v[key]}

                def set(self, key, value, tab=None, dry_run=False):
                    r = {"key": key, "before": self.v[key], "requested": value}
                    if dry_run:
                        return {**r, "dry_run": True}
                    self.v[key] = value
                    return {**r, "ok": True}
            s, want = Fake(), {"perimeters": "4", "fill_density": "30%"}
            s.apply_batch(want, dry_run=True)
            s.v["fill_density"] = "15%"
            r = s.apply_batch(want)
            check("preview: refused when a value has changed since, nothing written", r["ok"] is False and r["outdated_preview"] == {"fill_density": {"previewed": "20%", "now": "15%"}} and s.v["perimeters"] == "2", r)
            s.apply_batch(want, dry_run=True)
            check("preview: a fresh one is applied, without a preview it works as before", s.apply_batch(want)["ok"] and s.v["perimeters"] == "4" and s.apply_batch({"perimeters": "3"})["ok"])

            seen, jobs = m.visible_paint(["front", "Top"])
            check("visible faces: seam away from them and to the back, no support on them", seen == ["front", "up"] and [(j["kind"], j["mode"], j["region"]["facing"]) for j in jobs]
                  == [("seam", "block", "front"), ("seam", "enforce", "back"), ("supports", "block", "front"), ("supports", "block", "up")], jobs)
            try:
                m.visible_paint(["inside"])
                bad = False
            except ValueError:
                bad = True
            m.project_wishes(t / "A.3mf", purpose="strong", level=None)
            m.project_wishes(t / "A.3mf", visible=["front"])
            w = m.project_wishes(t / "a.3MF")
            check("project: purpose and visible faces are remembered, a wrong face is refused", bad and w["purpose"] == "strong" and w["visible"] == ["front"] and "level" not in w and m.project_wishes(None) == {}, w)
            m.open_project = lambda: None
            r = m.profile_recommend(read_live=False)
            check("purpose: without one and without a remembered one it asks", r["ok"] is False and "strong" in r["known"], r)

            f = t / "filament"
            f.mkdir()

            def tip(kind, temp, fan, notes="Print temp: 220-280\\u00b0C\\nFan speed: 20-60%"):
                (f / "X.ini").write_text(f'filament_type = {kind}\ntemperature = {temp}\nmin_fan_speed = {fan}\nfilament_notes = "{notes}"\n'.replace("\\u00b0", "\u00b0"), encoding="utf-8")
                return {c["key"]: c["suggested"] for c in m.strength_tip("0.20mm STRONG", "X", t)["changes"]}
            got = tip("PETG", 230, 40), tip("PETG", 260, 20), tip("PCTG", 250, 50), tip("FLEX", 230, 80), tip("PETG", 230, 40, "none")
            check("tips: PETG to 245 and not hotter, PCTG hot, flex a little hotter, no range = no temperature", got == ({"temperature": 245, "min_fan_speed": 30}, {"temperature": 245}, {"temperature": 270, "min_fan_speed": 30}, {"temperature": 240}, {"min_fan_speed": 30}), got)

            for n in ("Carbonfil PETG", "Maker PETG-CF", "Maker PLA-HR", "Glass PCTG"):
                (f / f"{n}.ini").write_text(f'filament_type = {"PETG" if "PETG" in n else "PCTG" if "PCTG" in n else "FLEX"}\ntemperature = 255\nmin_fan_speed = 50\nfilament_notes = "Print temp: 220-280"\n')
            check("tips: nothing for filled filament, the tests do not cover it", not any(m.strength_tip("0.20mm STRONG", n, t)["changes"] for n in ("Carbonfil PETG", "Maker PETG-CF", "Maker PLA-HR", "Glass PCTG")))
            full = asyncio.run(m.build_server().list_tools())
            m.USER_INI_FILE.write_text("[tools]\nset = small\n")
            small = asyncio.run(m.build_server().list_tools())
            size = lambda x: sum(len(q.description or "") for q in x)
            check("tools: shorter descriptions, small set with every name known", len(full) == 95 and size(full) < 36000 and {q.name for q in small} == set(m.TOOLS_SMALL) and size(small) < 11000, (len(full), size(full), len(small), size(small), set(m.TOOLS_SMALL) - {q.name for q in full}))
        finally:
            m.USER_INI_FILE, m.DATA_DIR, m.open_project = keep[:3]
            m.PREVIEWS.clear()



def offline_v289():
    """v2.8.9: warping alarm."""
    import json, tempfile
    from pathlib import Path
    keep = (m.USER_INI_FILE, m.CAMERA_FILE)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        m.USER_INI_FILE, m.CAMERA_FILE = t / "slicemate.ini", t / "camera_model.json"
        try:
            d = t / "run"
            d.mkdir()
            (d / "frames.jsonl").write_text("".join(json.dumps({"frame": f"f{i}.jpg", "time": "10:00:00", "state": "PRINTING", "z_mm": 1.0, "progress_pct": 5}) + "\n" for i in range(4)))
            (d / "state.json").write_text('{"running": false, "print": {"state": "STOPPED"}}')

            class Fake:
                state = "on"

                def __init__(self, folder):
                    pass

                def feed(self, path, z):
                    return {"z_mm": z, "lift_mm": 0.5, "corner": "front left", **({"alarm": True, "box": [1, 2, 3, 4]} if path.name == "f2.jpg" else {})}

            class Broken(Fake):
                def feed(self, path, z):
                    raise RuntimeError("x")
            told, off = [], type("Off", (), {"state": "x", "__init__": lambda s, *a: None, "feed": lambda *a: None})
            run = lambda w: m.inspect_loop(d, load=lambda: (lambda p: (0.0, None), "test"), notify=lambda *a: told.append(a[0]) or "ok", mark=lambda *a: None, check=off, shape=off, warp=w)
            st = run(Fake)
            check("warping: on by default, one message, the page tells it", told == ["SliceMate: a corner is lifting"] and st["warp"]["alarms"][0]["told"] == "ok"
                  and any("front left corner is lifting" in e["text"] for e in m.print_events(d, {"started": "2026-01-01 09:00:00"}, st, [])), (told, st))
            (d / "inspect.json").unlink()
            m.USER_INI_FILE.write_text("[warp]\nuse = silent\n")
            st = run(Fake)
            check("warping: silent = only written down", len(told) == 1 and "told" not in st["warp"]["alarms"][0])
            st = run(Broken)
            check("warping: an error never stops the detector", st["pictures"] == 4 and "off" in st["warp"]["state"], st)
            check("warping: no measured camera = nothing", m.WarpCheck(d).state.startswith("needs"))
            try:
                import numpy as np
                from PIL import Image, ImageDraw
            except ImportError:
                print("       (numpy or Pillow missing: picture test left out)")
                return
            m.CAMERA_FILE.write_text(json.dumps({"size": [1920, 1080], "made": "test", "projection": [0.77257777, -0.44429765, -0.47920195, 1.04916884, -0.30341174, -0.35629281, -0.76756115, 1.01046197, 0.22896682, 0.16514162, -0.50149674, -0.35075105, 0.19818325, 1.15875636, 0.63953069]}))
            g = "".join(f";LAYER_CHANGE\n;Z:{z:.1f}\n;TYPE:External perimeter\nG1 X75 Y60 Z{z:.1f} F3000\nG1 X175 E1\nG1 Y160 E1\nG1 X75 E1\nG1 Y60 E1\n" for z in np.arange(1, 16) * 0.2)
            (t / "a.gcode").write_text(g)
            facts, data = m.paths_of(m.print_lines(t / "a.gcode"), {})
            head = json.dumps(facts).encode()
            (d / "paths.bin").write_bytes(len(head).to_bytes(4, "little") + head + data)

            def play(lift, start=0):
                """90 pictures of a plate 100 x 100 mm whose front left corner lifts from picture 40 on."""
                w, out, rows = m.WarpCheck(d), [], []
                for i in range(90):
                    z = round(0.2 + i // 6 * 0.2, 1)
                    im = Image.new("RGB", (1920, 1080), (30, 175, 200))
                    up = lambda x, y: lift * max(0, i - 40) / 50 * max(0.0, 1 - np.hypot(x - 75, y - 60) / 40) ** 1.5
                    line = [(x, 60) for x in range(75, 176, 2)] + [(175, y) for y in range(60, 161, 2)] + [(x, 160) for x in range(175, 74, -2)] + [(75, y) for y in range(160, 59, -2)]
                    dr = ImageDraw.Draw(im)
                    for h in np.arange(0, z + 0.01, 0.1):
                        dr.polygon([tuple(v) for v in w.part.project(np.array([[x, y, up(x, y) + h - z] for x, y in line])).tolist()], fill=(200, 200, 200))
                    im.save(d / f"p{i}.png")
                    rows.append({"frame": f"p{i}.png", "state": "PRINTING", "z_mm": z, "progress_pct": 5})
                    (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
                    x = w.feed(d / f"p{i}.png", z) if i >= start else None
                    if x:
                        out.append((i, x))
                return w, out
            w, out = play(0)
            check("warping: a flat part gives nothing", w.state == "on" and len(w.edges) == 2 and out and max(x["lift_mm"] for _, x in out) < 0.15, (w.state, out[-2:]))
            w, out = play(1.5)
            hit = [(i, x["corner"]) for i, x in out if x.get("alarm")]
            check("warping: a lifting corner is found and named", hit and hit[0][1] == "front left" and 55 < hit[0][0] < 80, out[-3:])
            w, out = play(1.5, start=60)
            check("warping: found too when the inspection starts later", any(x.get("alarm") for _, x in out), (w.state, out[-3:]))
        finally:
            m.USER_INI_FILE, m.CAMERA_FILE = keep



def offline_v288():
    """v2.8.8: fine detail, place in the file, PrusaSlicer's own file, page opens itself."""
    import json, tempfile
    from pathlib import Path
    keep = (m.USER_INI_FILE, m.CAMERA_FILE, m.page_ask, tempfile.tempdir)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        m.USER_INI_FILE, m.CAMERA_FILE = t / "slicemate.ini", t / "camera_model.json"
        try:
            check("place in the file: newest value of a packet", m.file_place("<14>1 - x tm=2000000,v=4 sdpos v=100i 5000\nsdpos v=250i 105000\n") == [2.105, 250] and m.file_place("tm=1,v=4 cpu_usage v=3i 1") is None)
            g = "; caf\u00e9\nG1 F6000\n;LAYER_CHANGE\n;Z:0.2\n;TYPE:External perimeter\n;WIDTH:0.5\n;HEIGHT:0.2\nG1 X0 Y0 Z0.2\nG1 X10 E1\nG1 X20 E1\nG1 Y10 E1\n"
            (t / "a.gcode").write_bytes(g.encode())
            at = []
            facts, data = m.paths_of(m.print_lines(t / "a.gcode"), {}, places=at)
            raw = g.encode()
            check("place in the file: every line of the model knows its own", facts["lines"] == 2 and [raw[a:a + 7] for a in at] == [b"G1 X20 ", b"G1 Y10 "] and len(data) == 32, (facts["lines"], at))
            tmp = t / "tmp"
            tmp.mkdir()
            tempfile.tempdir = str(tmp)
            (tmp / ".123_0.gcode").write_bytes(raw)
            (tmp / "other.gcode").write_bytes(raw)
            check("PrusaSlicer's own file: found by its size", m.print_file_here("nobody_has_this_name.gcode", len(raw)) == tmp / ".123_0.gcode" and m.print_file_here("nobody_has_this_name.gcode", len(raw) + 1) is None)
            shown = []
            m.page_ask = lambda *a, **k: {"viewers": 0}
            m.page_show("http://127.0.0.1:1/", show=shown.append, sleep=lambda s: None)
            m.page_show("switched off in slicemate.ini", show=shown.append, sleep=lambda s: None)
            m.page_ask = lambda *a, **k: {"viewers": 1}
            m.page_show("http://127.0.0.1:2/", show=shown.append, sleep=lambda s: None)
            m.USER_INI_FILE.write_text("[page]\nopen = off\n")
            m.page_ask = lambda *a, **k: None
            m.page_show("http://127.0.0.1:3/", show=shown.append, sleep=lambda s: None)
            check("live page: opened once, not when it is seen already or switched off", shown == ["http://127.0.0.1:1/"], shown)

            d = t / "run"
            d.mkdir()
            (d / "frames.jsonl").write_text("".join(json.dumps({"frame": f"f{i}.jpg", "time": "10:00:00", "state": "PRINTING", "z_mm": 1.0, "progress_pct": 5}) + "\n" for i in range(5)))
            (d / "state.json").write_text('{"running": false, "print": {"state": "STOPPED"}}')

            def run(value, corners):
                told, width = [], m.picture_width
                m.picture_width = lambda p: 1920

                def look(self, *a):
                    if corners is None:
                        raise RuntimeError("x")
                    return corners
                none = type("N", (), {"state": "x", "__init__": lambda s, *a: None, "feed": lambda *a: None})
                for f in ("inspect.json", "inspect.jsonl"):
                    (d / f).unlink(missing_ok=True)
                try:
                    st = m.inspect_loop(d, load=lambda: (lambda p: (value, [1, 2, 3, 4]), "test"), notify=lambda *a: told.append(a[0]) or "ok", mark=lambda *a: None,
                                        check=none, shape=none, fine=type("F", (), {"__init__": lambda s, *a: None, "share": look}))
                finally:
                    m.picture_width = width
                return st, len(told), json.loads((d / "inspect.jsonl").read_text().splitlines()[0])
            st, n, row = run(0.5, 40)
            check("lettering: no alarm, the full score is kept in the log", n == 0 and st["highest"] == 0.2 and row["raw"] == 0.5 and row["fine_pct"] == 40, (st, row))
            check("lettering: a clear tangle still gives an alarm", run(0.75, 40)[1] == 1)
            check("elsewhere: the limit is unchanged", run(0.4, 10)[1] == 1)
            st, n, row = run(0.4, None)
            check("lettering: an error there never stops the detector", n == 1 and st["pictures"] == 5 and "off" in st["fine"], st)
            try:
                import numpy as np
            except ImportError:
                print("       (numpy missing: corner test left out)")
                return
            m.CAMERA_FILE.write_text(json.dumps({"size": [1920, 1080], "made": "test", "projection": [0.77257777, -0.44429765, -0.47920195, 1.04916884, -0.30341174, -0.35629281, -0.76756115, 1.01046197, 0.22896682, 0.16514162, -0.50149674, -0.35075105, 0.19818325, 1.15875636, 0.63953069]}))
            rows = [f"G1 X{x} Y100 F6000\nG1 X{x} Y120 E1\n" for x in range(100, 121)]  # plain lines
            rows += ["".join(f"G1 X{140 + i} Y{100 + j} F6000\nG1 X{140.6 + i} Y{100 + j} E1\nG1 X{140.6 + i} Y{100.6 + j} E1\nG1 X{140 + i} Y{100.6 + j} E1\n" for i in range(12)) for j in range(12)]
            (t / "b.gcode").write_text(";LAYER_CHANGE\n;Z:0.2\n;TYPE:External perimeter\nG1 Z0.2\n" + "".join(rows))
            facts, data = m.paths_of(m.print_lines(t / "b.gcode"), {})
            head = json.dumps(facts).encode()
            (d / "paths.bin").write_bytes(len(head).to_bytes(4, "little") + head + data + b"\0" * 4 * facts["lines"])
            f = m.FineDetail(d)

            def box(x0, y0, x1, y1):
                q = f.part.project(np.array([[x, y, 0.0] for x in (x0, x1) for y in (y0, y1)]))
                return [*q.min(0).tolist(), *q.max(0).tolist()]
            a, b = f.share(box(102, 102, 118, 118), 0.2, 1920), f.share(box(130, 96, 162, 122), 0.2, 1920)
            check("fine detail: many sharp corners of short lines, not plain lines", a == 0 and b > 12, (a, b))
        finally:
            m.USER_INI_FILE, m.CAMERA_FILE, m.page_ask, tempfile.tempdir = keep



def offline_v287():
    """v2.8.7: expected and seen. The picture test needs numpy and Pillow (as the inspection has them)."""
    import json, tempfile
    from pathlib import Path
    keep = (m.USER_INI_FILE, m.CAMERA_FILE)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        m.USER_INI_FILE, m.CAMERA_FILE = t / "slicemate.ini", t / "camera_model.json"
        try:
            check("part check: silent is the default, no camera = nothing", m.user_setting("expect", "use") == "silent" and m.camera_model() is None)
            m.CAMERA_FILE.write_text('{"size": [1920, 1080], "projection": [1, 2]}')
            check("part check: a damaged camera file is not used", m.camera_model() is None)
            d = t / "run"
            d.mkdir()
            (d / "frames.jsonl").write_text("".join(json.dumps({"frame": f"f{i}.jpg", "time": "10:00:00", "state": "PRINTING", "z_mm": 1.0, "progress_pct": 5}) + "\n" for i in range(4)))
            (d / "state.json").write_text('{"running": false, "print": {"state": "STOPPED"}}')

            class Fake:
                state = "on"

                def __init__(self, folder):
                    pass

                def feed(self, path, z):
                    return {"z_mm": z, "new_mm2": 300, "at_mm": [1, 2], "part": 0.5, **({"alarm": True} if path.name == "f2.jpg" else {})}

            class Broken(Fake):
                def feed(self, path, z):
                    raise RuntimeError("x")
            told, off = [], type("Off", (), {"state": "empty", "feed": lambda *a: None})
            run = lambda s: m.inspect_loop(d, load=lambda: (lambda p: (0.0, None), "test"), notify=lambda *a: told.append(a[0]) or "ok", mark=lambda *a: None, check=off, shape=s)
            st = run(Fake)
            check("part check: silent = written down, no message", not told and st["shape"]["alarm"]["new_mm2"] == 300 and "told" not in st["shape"]["alarm"] and len((d / "shape.jsonl").read_text().splitlines()) == 4, (told, st))
            m.USER_INI_FILE.write_text("[expect]\nuse = on\n")
            st = run(Fake)
            check("part check: on = one message", told == ["SliceMate: has the part moved?"] and st["shape"]["alarm"]["told"] == "ok", (told, st))
            st = run(Broken)
            check("part check: an error never stops the detector", st["pictures"] == 4 and "off" in st["shape"]["state"], st)
            try:
                import numpy as np
                from PIL import Image, ImageDraw
            except ImportError:
                print("       (numpy or Pillow missing: picture test left out)")
                return
            # a camera 300 mm above the front left corner, looking at the bed; a block 40 x 40 x 10 mm is printed
            eye, mid = np.array([-60.0, -60.0, 260.0]), np.array([125.0, 105.0, 0.0])
            f = (mid - eye) / np.linalg.norm(mid - eye)
            r = np.cross(f, [0, 0, 1.0])
            r /= np.linalg.norm(r)
            rot = np.array([r, np.cross(f, r), f])
            k = np.array([[1.3, 0, 0.96], [0, 1.3, 0.54], [0, 0, 1]])
            p = k @ np.c_[rot * 100, -rot @ eye]
            p = p / p[2, 3]
            m.CAMERA_FILE.write_text(json.dumps({"size": [1920, 1080], "made": "test", "projection": [*p.ravel()[:11].tolist(), 0, 0, 0.96, 0.54]}))
            g = ["M83\n"]
            for n in range(1, 51):
                g.append(f";LAYER_CHANGE\n;Z:{n * 0.2:g}\n;HEIGHT:0.2\nG1 Z{n * 0.2:g} F6000\n;TYPE:Solid infill\n;WIDTH:0.6\n")
                for i in range(66):
                    y = 90 + i * 0.6
                    g.append(f"G1 X{100 if i % 2 else 140} Y{y:g} F9000\nG1 X{140 if i % 2 else 100} E1 F6000\n")
            facts, body = m.paths_of(iter("".join(g).splitlines(True)), {})
            head = json.dumps(facts).encode()
            (d / "paths.bin").write_bytes(len(head).to_bytes(4, "little") + head + body)

            def play(gone):
                s, out = m.ShapeCheck(d), []
                for i in range(84):
                    z = round(0.2 + i * 0.1, 1)
                    im = Image.new("RGB", (960, 540), (40, 40, 42))
                    dr = ImageDraw.Draw(im)
                    q = lambda c, h=0: [tuple(v) for v in (s.project(np.array([[x, y, h - z] for x, y in c], float)) / 2).tolist()]
                    dr.polygon(q(((2, 2), (248, 2), (248, 208), (2, 208))), fill=(60, 190, 210))
                    if not (gone and i > 60):
                        for h in np.arange(0, z + 0.05, 0.5):
                            dr.polygon(q(((100, 90), (140, 90), (140, 129), (100, 129)), h), fill=(60, 60, 62))
                    im.save(d / "p.png")
                    x = s.feed(d / "p.png", z)
                    if x:
                        out.append((i, x))
                return s, out
            s, out = play(False)
            check("part check: a good print gives nothing", s.zero is not None and max(map(abs, s.zero)) <= 1 and out and max(x["new_mm2"] for _, x in out) < 30, (s.zero, out[-2:]))
            s, out = play(True)
            hit = [i for i, x in out if x.get("alarm")]
            check("part check: a part that is gone is found within about two minutes", len(hit) == 1 and 60 < hit[0] <= 72 and abs(out[-1][1]["at_mm"][0] - 120) < 25, out[-3:])
        finally:
            m.USER_INI_FILE, m.CAMERA_FILE = keep


def offline_v286():
    """v2.8.6: the inspection is kept running, position of the nozzle with every picture."""
    import json, socket, tempfile
    keep = (m.USER_INI_FILE, m.INSPECT_MODEL)
    try:
        d = m.Path(tempfile.mkdtemp())
        m.USER_INI_FILE, m.INSPECT_MODEL = d / "slicemate.ini", d / "model.onnx"
        m.INSPECT_MODEL.write_text("x")

        class Proc:
            code, killed = None, False
            poll = lambda self: self.code
            kill = lambda self: setattr(self, "killed", True)

        def keeper(name, codes):
            """codes: exit code of every start, None = keeps running"""
            f, procs, told = d / name, [], []
            f.mkdir()

            def launch(attempt):
                p = Proc()
                p.code = codes[min(attempt, len(codes) - 1)]
                procs.append((attempt, p))
                if p.code:
                    (f / "inspect.log").write_text("warning: x\nerror: no Python\n\n")
                else:
                    (f / "inspect.json").write_text(json.dumps({"running": True, "heartbeat": time.time(), "pictures": 1}))
                return p
            return m.InspectKeeper(f, launch, lambda a, b: told.append((a, b))), procs, told, f
        k, procs, told, f = keeper("second", [2, None])
        out = [k.step(t, True) for t in range(1000, 1060, 5)]
        check("inspection keeper: a failed start is repeated with the next Python, the reason is kept until it runs, nobody is alarmed",
              [a for a, _ in procs] == [0, 1] and not told and out[2]["inspect_error"] == "error: no Python" and out[-1] == {"inspect_starts": 2, "inspect_error": None}, (out, procs, told))
        k, procs, told, f = keeper("never", [2])
        for t in range(1000, 1200, 5):
            k.step(t, True)
        check("inspection keeper: gives up after the last try and tells it once", len(procs) == m.INSPECT_TRIES and len(told) == 1 and "error: no Python" in told[0][1] and k.step(2000, True) == {}, (procs, told))
        k, procs, told, f = keeper("hang", [None])
        k.step(1000, True)
        k.step(1005, True)
        (f / "inspect.json").write_text(json.dumps({"running": True, "heartbeat": time.time() - 999}))
        k.step(1030, True)
        early = len(procs)
        k.step(1100, True)
        over = keeper("over", [None])
        over[0].step(1000, False)
        check("inspection keeper: one that hangs is ended and started again, not too early; nothing is started after the print",
              early == 1 and [a for a, _ in procs] == [0, 0] and procs[0][1].killed and not over[1], (early, procs, over[1]))
        m.USER_INI_FILE.write_text("[inspect]\nuse = off\n")
        off = keeper("off", [None])
        check("inspection keeper: switched off = no start", off[0].step(1000, True) == {} and not off[1] and "switched off" in m.inspect_off())
        m.USER_INI_FILE.unlink()
        own = m.inspect_pythons()
        check("inspection: the Python of SliceMate comes first, the one of uv is the reserve", own[-1] == m.INSPECT_PYTHON and (len(own) == 1 or m.Path(own[0]).exists()), own)
        # started again during the print; never two at the same time
        f = d / "again"
        f.mkdir()
        (f / "state.json").write_text(json.dumps({"running": False}))
        alarm = [{"time": "x", "picture": "p"}]
        (f / "inspect.json").write_text(json.dumps({"running": True, "heartbeat": time.time() - 5, "alarms": alarm, "highest": 0.7}))
        loaded = []

        def load():
            loaded.append(1)
            return (lambda p: (0.1, None)), "test card"

        def beat(x):
            (f / "inspect.json").write_text(json.dumps({"running": True, "heartbeat": time.time() + 1, "alarms": alarm, "highest": 0.7}))
        m.inspect_loop(f, load, None, None, time.time, beat)
        two = len(loaded)
        (f / "inspect.json").write_text(json.dumps({"running": True, "heartbeat": time.time() - 5, "alarms": alarm, "highest": 0.7}))
        st = m.inspect_loop(f, load, None, None, time.time, lambda x: None)
        check("inspection: a second one ends by itself; after a restart the alarms of the print are kept", two == 0 and loaded == [1] and st["alarms"] == alarm and st["highest"] == 0.7, (two, loaded, st))
    finally:
        m.USER_INI_FILE, m.INSPECT_MODEL = keep
    # nozzle: printer packet -> picture line and nozzle.jsonl
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    pm, out = m.PrinterMetrics(port), socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    pm.open()
    none = pm.nozzle()
    for i in range(12):
        out.sendto(f"<14>1 - x buddy - - - msg=1,tm=1,v=4 pos_x v={10 + i}.5 5\npos_y v=20.25 6\npos_z v=0.4 7\n".encode(), ("127.0.0.1", port))
        time.sleep(0.05)
    here, way = pm.nozzle(), pm.new_way()
    rest = pm.new_way()
    pm.here = (time.monotonic() - 5, [1, 2, 3])
    old = pm.nozzle()
    pm.close()
    out.close()
    check("nozzle position: newest one for the picture, none when it is old, the way is thinned and handed over once",
          none is None and here == [21.5, 20.25, 0.4] and 1 <= len(way) <= 5 and way[0][1:] == (10.5, 20.25, 0.4) and not rest and old is None, (here, way, rest, old))

    class Way:
        n = 0
        open = lambda self: True
        close = lambda self: None
        values = lambda self: {}
        nozzle = lambda self: [1.5, 2.5, 0.2]

        def new_way(self):
            self.n += 1
            return [(1000.0 + self.n, 1, 2, 3)]
    f, clock, puts = m.Path(tempfile.mkdtemp()), [1000.0], []

    class Cam:
        poll = kill = lambda self: None

    def sleep(x):
        clock[0] += 1
        if puts and clock[0] % 10 == 0:
            puts[-1](b"\xff\xd8x\xff\xd9")
    steps = []

    class Keep:
        def step(self, t, active):
            steps.append(active)
            if len(steps) == 2:
                raise RuntimeError("keeper broken")
            return {"inspect_starts": 1}
    st = m.watch_loop(f, 10, lambda i, put: puts.append(put) or Cam(), lambda: {"state": "PRINTING" if clock[0] < 1060 else "FINISHED", "job": {"file": "a.gcode"}}, lambda: clock[0], sleep, Way(), Keep())
    rows, way = m.read_jsonl(f / "frames.jsonl"), m.read_jsonl(f / "nozzle.jsonl")
    check("watcher: position of the nozzle in every picture line, its way in nozzle.jsonl on the same clock; an error of the keeper does not stop the pictures",
          rows and all(r["nozzle"] == [1.5, 2.5, 0.2] for r in rows) and way[0] == [1.0, 1, 2, 3] and st["ended"] == "print over (FINISHED)" and True in steps and steps[-1] is False and "keeper broken" in st["inspect_error"], (rows[:2], way[:2], st, steps))


def offline_v283():
    """v2.8.3: print started during the transfer (job says size 0), progress reported during the warm-up."""
    keep, asked = (m.prusalink_get, m.OUTLINE_PAUSE_S, m.OUTLINE_TRIES), []
    sizes = [500, 900, 2000, 2000, 2000]
    job = {"file": {"display_name": "part.gcode", "name": "PART~1.GCO", "path": "/usb", "size": 0, "refs": {"download": "/usb/PART~1.GCO"}}}

    def get(path, timeout=5):
        asked.append(path)
        if path == "/api/v1/job":
            if len(asked) == 1:
                raise OSError("busy")
            return job
        return {"size": sizes.pop(0)}
    try:
        m.prusalink_get, m.OUTLINE_PAUSE_S = get, 0
        got = m.job_file("part.gcode")
        check("printed file: started during the transfer, size asked from the file until it no longer grows",
              got == (2000, "/usb/PART~1.GCO") and asked[-1] == "/api/v1/files/usb/PART~1.GCO" and len(sizes) == 1, (got, asked))
        m.OUTLINE_TRIES = 3
        try:
            m.job_file("other.gcode")
            why = ""
        except ValueError as e:
            why = str(e)
        check("printed file: gives up after the last try", "does not tell" in why, why)
    finally:
        m.prusalink_get, m.OUTLINE_PAUSE_S, m.OUTLINE_TRIES = keep
    p = {"state": "PRINTING", "progress_pct": 10, "nozzle": 170, "nozzle_target": 170, "z_mm": 40}
    check("start of the print: 10 % during the warm-up is not a start, the same at print temperature is",
          not m.print_started(p) and m.print_started({**p, "nozzle": 265, "nozzle_target": 265}) and "p.nozzle_target<=170" in m.page_html())
    hot = {**p, "nozzle": 250, "nozzle_target": 265, "z_mm": 15, "remaining_s": None}
    check("start of the print: heating to print temperature with a false 10 % is not a start, at the bed it is, with a remaining time too",
          not m.print_started(hot) and not m.print_started({**hot, "nozzle": 265}) and m.print_started({**hot, "nozzle": 265, "z_mm": 0.2}) and m.print_started({**hot, "nozzle": 265, "remaining_s": 900}))


def offline_v282():
    """v2.8.2: mid-air check, bed check, fixed camera for the model."""
    import json, tempfile
    from pathlib import Path

    def layer(n, *lines):
        z = n * 0.2
        out = [f";LAYER_CHANGE\n;Z:{z:g}\n;HEIGHT:0.2\nG1 Z{z:g} F6000\n;TYPE:External perimeter\n;WIDTH:0.45\n"]
        for (x0, y0), *more in lines:
            out.append(f"G1 X{x0} Y{y0} F9000\n" + "".join(f"G1 X{x} Y{y} E1 F1800\n" for x, y in more))
        return "".join(out)
    wall, isle = [(10, 10), (30, 10), (30, 30), (10, 30), (10, 10)], [(50, 50), (55, 50), (55, 55), (50, 50)]

    def judge(g):
        r = m.MidAirRule()
        for v in m.gcode_moves(g.splitlines(True)):
            r.feed(v)
        return r.result()
    r = judge("M83\n" + layer(1, wall) + layer(2, wall) + layer(3, wall, isle) + layer(4, wall, isle))
    check("mid-air: a new island is found once, with its place", r and r["count"] == 1 and r["worst"]["layer"] == 3 and abs(r["worst"]["x_mm"][0] - 49.8) < 0.7 and abs(r["worst"]["y_mm"][1] - 55.2) < 0.7, r)
    arm = [(30, 20), (45, 20)]
    ok = judge("M83\n" + layer(1, wall, isle) + layer(2, wall, isle) + layer(3, wall, isle, arm) + layer(4, [(x + 0.2, y) for x, y in wall], isle))
    check("mid-air: overhangs, bridges from a wall and objects from the bed are fine", ok is None, ok)
    two = judge("M83\n" + layer(1, wall) + layer(2, wall) + layer(1, isle) + layer(2, isle))
    check("mid-air: objects printed one after another are fine", two is None, two)
    sup = layer(2, wall) + ";TYPE:Support material\nG1 X49 Y52 F9000\nG1 X56 Y52 E1 F1800\n"
    held = judge("M83\n" + layer(1, wall, isle) + sup + layer(3, wall, isle))
    check("mid-air: a support below counts", held is None, held)

    keep = (m.USER_INI_FILE, m.WATCH_DIR, m.inspect_area)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        m.USER_INI_FILE, m.WATCH_DIR = t / "slicemate.ini", t / "watch"
        try:
            v = {"turn": -51, "tilt": 40, "lean": 4.6, "distance": 364, "size": 64}
            r = m.view_save({**v, "eye": [-92.94, -64.8, 217.9], "focus": 0.878})
            check("view: fixed camera is saved and read", r["ok"] and r["view"]["eye"] == [-92.9, -64.8, 217.9] and r["view"]["focus"] == 0.878, r)
            bad = [m.view_save({**v, "eye": e, "focus": f})["ok"] for e, f in (([1, 2], 1), ([1, 2, "x"], 1), ([1, 2, 3], None), ([1, 2, 3], 99))]
            check("view: wrong camera places are refused", not any(bad) and m.view_eye()["eye"] == [-92.9, -64.8, 217.9], bad)
            check("view: back to a fixed angle", m.view_save({**v, "eye": None})["ok"] and m.view_eye()["eye"] is None)

            d = m.WATCH_DIR / "20270101_100000"
            d.mkdir(parents=True)
            rows = [{"frame": f"frame_{i:05d}.jpg", "time": "10:00:00", "state": "PRINTING", "z_mm": 10.0 if i < 10 else 0.2, "progress_pct": 0 if i < 12 else 1} for i in range(14)]
            (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            for r in rows:
                (d / r["frame"]).write_bytes(b"x")
            check("bed check: quiet warm-up pictures are kept, at most BED_KEEP", m.bed_learn(d) == 2 and [len(v) for v in m.bed_files().values()] == [2] and list(m.bed_files()) == [10.0], m.bed_files())

            class Fake:
                state = "empty"

                def feed(self, path, z):
                    self.state = "something is there"
                    return [1, 2, 3, 4] if path.name == "frame_00010.jpg" else None
            told = []
            (d / "state.json").write_text(json.dumps({"running": False, "print": {"state": "FINISHED"}}))
            st = m.inspect_loop(d, load=lambda: (lambda p: (0.0, None), "test"), notify=lambda *a: told.append(a[0]) or "ok", mark=lambda *a: None, check=Fake)
            check("bed check: one message, nothing learned from a doubtful start", told == ["SliceMate: is the bed empty?"] and "bed_learned" not in st and st["bed"]["told"] == "ok", (told, st))
            class Broken(Fake):
                def feed(self, path, z):
                    raise RuntimeError("x")
            seen = []
            st = m.inspect_loop(d, load=lambda: (lambda p: seen.append(p.name) or (0.0, None), "test"), notify=lambda *a: "ok", mark=lambda *a: None, check=Broken)
            no = m.inspect_loop(d, load=lambda: (lambda p: seen.append(p.name) or (0.0, None), "test"), notify=lambda *a: "ok", mark=lambda *a: None, check=lambda: 1 / 0)
            check("bed check: an error never stops the detector", len(seen) == 10 and st["ended"] == no["ended"] == "watcher ended" and "off" in no["bed"]["state"], (seen, st, no))
        finally:
            m.USER_INI_FILE, m.WATCH_DIR, m.inspect_area = keep


def offline_v281():
    """v2.8.1: real nozzle position, from the printer's packet to the live page."""
    import json, socket, threading, time, urllib.request
    pack = ("<14>1 - 00:00:00:00:00:00 buddy - - - msg=3325,tm=469710055,v=4 pos_y v=-18.998495 -295\npos_z v=0.200000 -285\npos_x v=10.000763 11719\npos_y v=-18.998495 11726\npos_z v=0.200000 11730\n"
            "stp_stall v=0i 44702\npos_x v=12.5 23720\npos_y v=-18.5 23727\npos_z v=0.2 23732\npos_x v=13 34000\nchamber_temp v=41.5 34010\ncpu_usage v=86i 34020\n")
    want = [[469.7218, 10.001, -18.998, 0.2], [469.7338, 12.5, -18.5, 0.2]]
    got = m.nozzle_points(pack)
    check("nozzle position: read from the printer's packet, only whole points", got == want and m.nozzle_points("chamber_temp v=41.5 34010") == [], got)
    srv = m.page_server(0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    free = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    free.bind(("127.0.0.1", 0))
    port = free.getsockname()[1]
    free.close()
    pm = m.PrinterMetrics(port, srv.server_address[1])
    try:
        check("nozzle position: listening", pm.open() and srv.feed.sock is not None)
        with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}/nozzle", timeout=10) as r:
            out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            out.sendto(b'[["x"]]', ("127.0.0.1", srv.server_address[1] + 1))
            time.sleep(0.2)
            out.sendto(pack.encode(), ("127.0.0.1", port))
            line = r.readline().decode()
            out.close()
            check("nozzle position: arrives at the page, wrong data is dropped", r.headers["Content-Type"] == "text/event-stream" and line.startswith("data: ") and json.loads(line[6:])["p"] == want, line)
        v = pm.values()
        check("nozzle position: the other values still arrive", v.get("chamber") == 41.5 and v.get("cpu") == 86, v)
    finally:
        pm.close()
        srv.feed.close()
        srv.shutdown()
        srv.server_close()


def offline_v2724():
    """v2.7.24: status line in the notes of a preset that SliceMate did not make: only that line changes."""
    import tempfile
    d = m.Path(tempfile.mkdtemp())
    (d / "filament").mkdir()
    f = d / "filament" / "Mine.ini"
    text = ('filament_notes = "Mine v1.0\\nCalibration: DataSheet Calibrated\\n\\nTDS \\"x\\" 100\u00b0C"\r\nfilament_type = PLA\r\ntemperature = 215\r\n'
            'filament_max_volumetric_speed = 20\r\nextrusion_multiplier = 1\r\nstart_filament_gcode = "M572 S0.02"\r\n')
    put = lambda t: f.write_bytes(t.encode("utf-8"))
    get = lambda: f.read_bytes().decode("utf-8")
    done = lambda **v: {"status": "done", "values": v}
    s = {"filament": "mine", "nozzle_mm": 0.6, "high_flow": True, "level": "standard", "results": {}, "tests": {}}
    keep = (m.PRESET_VERSIONS_DIR, m.slicer_open)
    is_open = [False]
    try:
        m.PRESET_VERSIONS_DIR, m.slicer_open = d / "versions", lambda: is_open[0]
        put(text)
        none = m.calib_status_mark(s, d)
        s["results"]["temperature"] = done(temperature=215.0)
        is_open[0] = True
        wait = m.calib_status_mark(s, d)
        same = get() == text
        is_open[0] = False
        a = m.calib_status_mark(s, d)
        part = get()
        old = "Calibration: DataSheet Calibrated"
        check("status: nothing before the first test, waits for an open PrusaSlicer, then only the line changes and the old file is kept", none is None and same
              and wait["close_prusaslicer"] and wait["status"] == "DataSheet" and a["ok"] and a["status"] == "Partly" and part == text.replace(old, a["line"])
              and a["line"].startswith("Calibration: Partly Calibrated (0.6 mm HF nozzle, 20") and m.Path(a["before_kept"]).read_bytes().decode("utf-8") == text
              and m.calib_status_mark(s, d) is None, (none, wait, a, part))
        s["results"].update(max_flow=done(filament_max_volumetric_speed=24.0), pressure_advance=done(pressure_advance=0.02), flow=done(extrusion_multiplier=1.0))
        b = m.calib_status_mark(s, d)
        kept = get() == part
        put(part.replace("speed = 20", "speed = 24"))
        c = m.calib_status_mark(s, d)
        full = get()
        check("status: Fully only when the saved preset has the results", b["status"] == "Partly" and b["not_in_preset"] == ["filament_max_volumetric_speed"] and kept
              and c["ok"] and c["status"] == "Fully" and "Fully Calibrated (0.6 mm HF nozzle, " in full and full.count("Calibration: ") == 1, (b, c, full))
        one = {**s, "level": "temperature", "results": {"temperature": done(temperature=220.0)}}
        put(text.replace(old, ""))
        bare = m.calib_status_mark(s, d)
        put(full)
        check("status: a single repeated test does not set Fully back; a preset without the line stays untouched", m.calib_status_mark(one, d) is None and get() == full
              and bare is None and m.calib_status_of(one)[0] == "Partly" and m.calib_status_mark({**s, "filament": "nothing"}, d) is None, bare)
        check("status: a new line goes below the first line, an old one is replaced", m.calib_status_text("A\nB", "DataSheet") == "A\nCalibration: DataSheet Calibrated\nB"
              and m.calib_status_text("A\nCalibration: Partly Calibrated (x, y)\nB", "Fully", "z") == "A\nCalibration: Fully Calibrated (z)\nB"
              and m.calib_status_text("", "DataSheet") == "Calibration: DataSheet Calibrated" and m.calib_status_get("Calibrated on 2026") is None)
    finally:
        m.PRESET_VERSIONS_DIR, m.slicer_open = keep


def offline_v2721():
    """v2.7.21: angles of the model on the live page."""
    import json, tempfile, threading, urllib.request
    from pathlib import Path
    keep = (m.USER_INI_FILE, m.WATCH_DIR)
    with tempfile.TemporaryDirectory() as t:
        m.USER_INI_FILE, m.WATCH_DIR = Path(t) / "slicemate.ini", Path(t) / "watch"
        try:
            g = [";LAYER_CHANGE\n", ";Z:0.2\n", ";HEIGHT:0.2\n", ";TYPE:External perimeter\n", ";WIDTH:0.6\n", "G1 X10 Y10 Z.2 F18000\n", "G1 F1800\n", "G1 X20 E1\n", "G1 X30 E1 F6000\n", "G1 X40 E1\n", "G1 X40 Y30 E1 F30000\n"]
            f, b = m.paths_of(iter(g), {})
            check("nozzle speed: kept per line, straight pieces are only joined at the same speed", [b[i * 16 + 15] for i in range(f["lines"])] == [30, 100, 255], (f["lines"], list(b)))
            check("view: defaults without slicemate.ini", m.view_angles() == {"turn": -41, "tilt": 29, "lean": 0, "distance": 0, "size": 100}, m.view_angles())
            m.USER_INI_FILE.write_bytes("\ufeff; my notes\r\n[page]\r\n; port\r\nport = 8767\r\nview_tilt = 12\r\n\r\n[metrics]\r\nport = 8514\r\n".encode("utf-8"))
            r = m.view_save({"turn": -50, "tilt": 40.5, "lean": 2, "distance": 280, "size": 72})
            s = m.USER_INI_FILE.read_bytes().decode()
            check("view: saving keeps comments, order and other sections", r["ok"] and s == "; my notes\r\n[page]\r\n; port\r\nport = 8767\r\nview_tilt = 40.5\r\nview_turn = -50\r\nview_lean = 2\r\n"
                  "view_distance = 280\r\nview_size = 72\r\n\r\n[metrics]\r\nport = 8514\r\n" and m.user_setting("metrics", "port") == "8514", s)
            bad = [m.view_save({"turn": -50, "tilt": x, "lean": 2, "distance": 0, "size": 100})["ok"] for x in (91, None, "40\nport = 1", True, float("nan"))]
            check("view: wrong values are refused, file unchanged", not any(bad) and m.USER_INI_FILE.read_bytes().decode() == s, bad)
            m.USER_INI_FILE.write_text("[page]\nview_turn = abc\nview_tilt = 500\nview_lean = 1,5\n")
            check("view: unreadable values fall back, others are limited", m.view_angles() == {"turn": -41, "tilt": 89, "lean": 1.5, "distance": 0, "size": 100}, m.view_angles())
            srv = m.page_server(0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                def post(head):
                    q = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/view", json.dumps({"turn": 10, "tilt": 20, "lean": 0, "distance": 0, "size": 100}).encode(), head)
                    try:
                        with urllib.request.urlopen(q, timeout=10) as f:
                            return json.loads(f.read())["ok"]
                    except urllib.error.HTTPError as e:
                        return e.code
                check("view: the page saves, a foreign page cannot", post({}) == 403 and post({"X-SliceMate": "1"}) is True and m.view_angles()["turn"] == 10, m.view_angles())
            finally:
                srv.shutdown()
                srv.server_close()
        finally:
            m.USER_INI_FILE, m.WATCH_DIR = keep


def offline_v2720():
    """v2.7.20: value alarms."""
    import json, tempfile
    from pathlib import Path
    good = {"state": "PRINTING", "progress_pct": 20, "nozzle": 265.0, "nozzle_target": 265.0, "bed": 105.0, "bed_target": 105.0, "chamber": 42.0, "fan_hotend": 8200, "z_mm": 9}

    def play(steps, start=None):
        """steps = [(seconds, changed values, errors per look)]; returns [(second, kind, alarm)]"""
        g, t, err, out = m.ValueGuard(), 0, 0, []
        for secs, change, bad in steps:
            for _ in range(int(secs / 5)):
                err += bad
                out += [(t, k, a) for k, a, _ in g.feed({**(start or good), **change}, err, t)]
                t += 5
        return out
    calm = play([(3600, {}, 0)])
    warm = play([(1500, {"nozzle": 130, "nozzle_target": 130, "bed": 60, "progress_pct": 0, "z_mm": 10}, 0), (90, {"nozzle": 200, "progress_pct": 0, "z_mm": 15}, 0), (1200, {}, 0)])
    end = play([(1200, {}, 0), (600, {"nozzle": 120, "nozzle_target": 0, "bed": 80, "bed_target": 0, "chamber": 30, "fan_hotend": 8000}, 0), (600, {"state": "FINISHED", "nozzle": 40, "nozzle_target": 0, "bed_target": 0, "fan_hotend": 0}, 0)])
    check("value alarms: silent in a normal print, during warm-up and cooling down", calm == warm == end == [], (calm, warm, end))
    fan = play([(600, {}, 0), (10, {"fan_hotend": 0}, 0), (60, {}, 0), (60, {"fan_hotend": 0}, 0), (60, {}, 0)])
    noz = play([(600, {}, 0), (300, {"nozzle": 240}, 0)])
    bed = play([(900, {}, 0), (300, {"bed": 90}, 0)])
    room = play([(1200, {}, 0), (600, {"chamber": 33}, 0)])
    new = play([(600, {}, 0), (120, {"nozzle": 240, "nozzle_target": 230}, 0), (300, {"nozzle": 230, "nozzle_target": 230}, 0)])
    check("value alarms: fan, nozzle, bed, chamber, each once and only after a while; a short dip and a new target are no alarm; back to normal is noted",
          [x[1:] for x in fan] == [("fan", True), ("fan", False)] and fan[0][0] >= 690 and [x[1:] for x in noz] == [("nozzle", True)] and [x[1:] for x in bed] == [("bed", True)]
          and [x[1:] for x in room] == [("chamber", True)] and new == [], (fan, noz, bed, room, new))
    pause = play([(600, {}, 0), (60, {"state": "PAUSED"}, 0)])
    help_ = play([(600, {}, 0), (60, {"state": "ATTENTION"}, 0)])
    link = play([(600, {}, 0), (20, {}, 1), (300, {}, 0), (300, {}, 1)])
    check("value alarms: pause, printer needs help, printer does not answer; one lost answer is no alarm",
          [x[1] for x in pause] == ["pause"] and [x[1] for x in help_] == ["state"] and [x[1] for x in link] == ["link"] and link[0][0] > 920, (pause, help_, link))
    with tempfile.TemporaryDirectory() as td:
        d, told, clock = Path(td), [], [1000.0]

        def step(s):
            clock[0] += s
            (d / "state.json").write_text(json.dumps({"running": True, "heartbeat": min(clock[0], 1400), "print": {**good, "fan_hotend": 0 if clock[0] > 1100 else 8200}}))
        step(0)
        st = m.guard_loop(d, notify=lambda *a: told.append(a[1]) or "ok", now=lambda: clock[0], sleep=step)
        rows = [json.loads(x) for x in (d / "guard.jsonl").read_text().splitlines()]
        ev = m.print_events(d, {"started": "2027-01-01 00:00:00", "running": True}, None, [])
        check("value alarms: message sent once, a stopped watcher is told, both appear in the event list", [r["kind"] for r in rows] == ["fan", "watcher"] and len(told) == 2 and "Hotend fan" in told[0]
              and "Nothing was stopped" in told[0] and st["alarms"] == 2 and not m.guard_state(d)["on"] and [e["kind"] for e in ev[1:]] == ["bad", "bad"], (rows, told, ev))


def offline_v2719():
    """v2.7.19: slider in Firefox."""
    h = m.page_html()
    check("live page: the layer slider has a line in Chrome and in Firefox", "::-webkit-slider-runnable-track" in h and "::-moz-range-track" in h and "::-moz-range-progress" in h)


def offline_v2718():
    """v2.7.18: new live page: 3D lines, events, history."""
    import json, struct, tempfile
    from pathlib import Path
    g = ("M83\n;LAYER_CHANGE\n;Z:0.2\n;HEIGHT:0.2\nG1 Z0.2\n;WIDTH:0.5\n;TYPE:External perimeter\nG1 X10 Y10 F6000\nG1 X20 Y10 E1\nG1 X30 Y10 E1\nG1 X30 Y20 E1\nG1 E-0.8\nG1 X50 Y50\nG1 E0.8\n;TYPE:Internal infill\nG1 X60 Y50 E1\n"
         ";LAYER_CHANGE\n;Z:0.4\n;HEIGHT:0.2\nG1 Z0.4\n;TYPE:Support material\nG1 X10 Y10\nG1 X20 Y10 E2\n").splitlines(True)
    cfg = {"filament_diameter": "1.75", "filament_density": "1.07", "filament_type": "ASA", "bed_shape": "0x0,250x0,250x220,0x220", "layer_height": "0.2"}
    f, b = m.paths_of(iter(g), cfg)
    rows = [struct.unpack("<4h2H4B", b[i:i + 16]) for i in range(0, len(b), 16)]
    few = m.paths_of(iter(g), cfg, most=3)[0]["lines"]
    per_mm = 3.14159265 * 0.875 ** 2 * 1.07 / 1000
    check("3D view: lines in printing order, straight pieces joined, kinds, layers; retractions do not count as filament; infill is left out first",
          rows == [(1000, 1000, 3000, 1000, 20, 1, 0, 50, 20, 100), (3000, 1000, 3000, 2000, 20, 1, 0, 50, 20, 100), (5000, 5000, 6000, 5000, 20, 1, 2, 50, 20, 100), (1000, 1000, 2000, 1000, 40, 2, 6, 50, 20, 100)]
          and abs(f["grams"][0] - 4 * per_mm) < 0.001 and abs(f["grams"][1] - 6 * per_mm) < 0.001 and f["bed"] == [250, 220] and f["material"] == "ASA" and few == 3, (rows, f, few))
    fr = [{"time": "23:59:00", "state": "PRINTING", "progress_pct": 0}, {"time": "23:59:30", "state": "PRINTING", "progress_pct": 1}, {"time": "00:10:00", "state": "PAUSED", "progress_pct": 20},
          {"time": "00:20:00", "state": "PRINTING", "progress_pct": 26}, {"time": "00:40:00", "state": "PRINTING", "progress_pct": 80}, {"time": "00:50:00", "state": "FINISHED", "progress_pct": 100}]
    e = m.print_events(None, {"started": "2027-01-01 23:50:00", "running": True}, {"alarms": [{"time": "00:15:00", "score": 0.7}]}, fr)
    check("event list: start, first layer, pause, alarm, quarters, end, in the right order over midnight",
          [x["text"] for x in e] == ["Watching started", "First layer is being printed", "Paused", "Spaghetti alarm 1, score 0.7", "Printing again", "25 % done", "50 % done", "75 % done", "Finished"], [x["text"] for x in e])
    keep = m.WATCH_DIR
    with tempfile.TemporaryDirectory() as td:
        try:
            m.WATCH_DIR = Path(td)
            for name, state, alarms in (("20270101_100000", "FINISHED", []), ("20270102_100000", "STOPPED", [{"score": 0.7}])):
                d = Path(td) / name
                d.mkdir()
                (d / "state.json").write_text(json.dumps({"started": "2027-01-01 10:00:00", "running": False, "frames": 9, "print": {"state": state, "file": "part.bgcode", "elapsed_s": 5400, "progress_pct": 40}}))
                (d / "inspect.json").write_text(json.dumps({"running": False, "alarms": alarms, "highest": 0.7}))
            (Path(td) / "20270101_100000" / "timelapse.mp4").write_bytes(b"film")
            h = m.print_history()
            check("print history: newest first, result, video, sums", [r["result"] for r in h["runs"]] == ["stopped", "finished"] and h["runs"][1]["video"] and h["runs"][1]["progress_pct"] == 100
                  and h["runs"][0]["file"] == "part" and h["sums"] == {"prints": 2, "hours": 3.0, "finished": 1, "ended": 2, "alarms": 1, "real": 0}, h)
            import threading, urllib.request, urllib.error
            s = m.page_server(0)
            threading.Thread(target=s.serve_forever, daemon=True).start()
            u = f"http://127.0.0.1:{s.server_address[1]}"
            film = urllib.request.urlopen(u + "/run/20270101_100000/timelapse.mp4", timeout=5).read()
            bad = []
            for x in ("/run/20270101_100000/state.json", "/run/../slicemate.ini", "/run/20270103_100000/live.jpg"):
                try:
                    urllib.request.urlopen(u + x, timeout=5)
                except urllib.error.HTTPError as err:
                    bad.append(err.code)
            s.shutdown()
            s.server_close()
            check("print history: only the picture and the video of a run can be fetched", film == b"film" and bad == [404] * 3, bad)
        finally:
            m.WATCH_DIR = keep
    page = m.page_html()
    check("live page: nothing is loaded from the internet, one page with 3D view, history and movable cards", "http://" not in page.replace("http://www.w3.org", "") and "https://" not in page and "webgl2" in page and 'id="past"' in page and "slicemate-cards" in page)


def offline_v2717():
    """v2.7.17: live video on the page."""
    import threading, urllib.request

    class Camera:
        """ffmpeg that sends numbered pictures."""
        made, ended = 0, 0

        def __init__(self, put):
            Camera.made += 1
            self.run = True

            def send():
                n = 0
                while self.run:
                    n += 1
                    put(b"\xff\xd8 %d \xff\xd9" % n)
                    time.sleep(0.02)
            threading.Thread(target=send, daemon=True).start()

        def poll(self):
            return None if self.run else 0

        def kill(self):
            Camera.ended += 1
            self.run = False
    keep = m.user_setting
    on = ["on"]
    s = m.page_server(0)
    s.video = m.LiveVideo(Camera)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_address[1]}/live.mjpg"
    try:
        m.user_setting = lambda a, b: on[0] if (a, b) == ("page", "video") else keep(a, b)
        idle = (Camera.made, s.video.state())
        a, b = urllib.request.urlopen(url, timeout=5), urllib.request.urlopen(url, timeout=5)
        first, second = a.read(2000), b.read(2000)
        both = (Camera.made, s.video.viewers, s.video.state()["age"])
        a.close()
        time.sleep(0.3)
        one = (Camera.ended, s.video.viewers)
        b.close()
        for _ in range(100):
            if Camera.ended:
                break
            time.sleep(0.02)
        after = (Camera.ended, s.video.viewers, s.video.state()["age"])
        again = urllib.request.urlopen(url, timeout=5)
        more = again.read(300)
        again.close()
        on[0] = "off"
        try:
            urllib.request.urlopen(url, timeout=5)
            off = 200
        except urllib.error.HTTPError as e:
            off = e.code
        check("live video: camera only opened while somebody looks, once for two viewers, closed after the last one, opened again, can be switched off",
              idle == (0, {"on": True, "age": None}) and first.count(b"--picture") > 5 and b"image/jpeg" in second and both[:2] == (1, 2) and both[2] < 2 and one == (0, 1)
              and after == (1, 0, None) and b"--picture" in more and Camera.made == 2 and off == 404, (idle, both, one, after, Camera.made, off))
    finally:
        m.user_setting = keep
        s.video.close()
        s.shutdown()
        s.server_close()


def offline_v2716():
    """v2.7.16: only the area of the bed counts."""
    keep = m.user_setting
    text = [""]
    try:
        m.user_setting = lambda s, k: text[0] if (s, k) == ("inspect", "area") else keep(s, k)
        none = m.inspect_area()
        text[0] = "13.8,22.7 39.3,0 74,0 93.8,21.1 93.8,45.4 81.3,83.3 69.3,100 40.1,100 27.1,65.7 15.6,37"
        a = m.inspect_area()
        at = lambda x, y: bool(m.in_area(x / 1920, y / 1080, a))
        real = [(990, 910), (995, 915), (300, 270), (1790, 250), (1000, 60), (1500, 800), (600, 760), (1000, 1070)]  # tangle of 27 Dec, corners of the bed high and low
        false = [(34, 1010), (1856, 286), (1901, 276), (631, 34), (1814, 467)]  # spots on the frame that were seen in real prints
        bad = []
        for text[0] in ("10,10 20,20", "a,b c,d e,f", "10,10 20,20 130,5"):
            try:
                m.inspect_area()
            except ValueError:
                bad.append(1)
        check("inspection area: bed in all heights inside, false spots on the frame outside, empty = whole picture, wrong text is reported",
              none == [] and all(at(*p) for p in real) and not any(at(*p) for p in false) and len(bad) == 3, ([at(*p) for p in real], [at(*p) for p in false], bad))
    finally:
        m.user_setting = keep


def offline_v2715():
    """v2.7.15: live page on one screen."""
    h = m.page_html()
    check("live page: fills a computer screen without scrolling, small windows keep the long page", "@media(min-width:1200px) and (min-height:700px)" in h and "@media(max-width:1000px)" in h)


def offline_v2714():
    """v2.7.14: the real object on the live page."""
    import json, struct, tempfile, zlib
    from pathlib import Path
    seg = lambda x0, x1, y, e=1: f"G1 X{x0} Y{y} F6000\nG1 X{x1} Y{y} E{e}\n"
    g = "M83\n;TYPE:Custom\nG1 X0 Y0 F6000\nG1 X90 Y0 E9\n"
    for i in range(1, 501):
        z = round(i * 0.2, 1)
        g += f";LAYER_CHANGE\n;Z:{z}\n;HEIGHT:0.2\nG1 Z{z}\n;WIDTH:0.5\n;TYPE:Skirt/Brim\n{seg(0, 90, 0)}" if i == 1 else f";LAYER_CHANGE\n;Z:{z}\n;HEIGHT:0.2\nG1 Z{z}\n;WIDTH:0.5\n"
        g += ";TYPE:External perimeter\n" + (seg(10.25, 19.75, 5) if i <= 250 else seg(10.25, 39.75, 5)) + (";TYPE:Support material\n" + seg(30.25, 34.75, 5) if i <= 250 else "")
    o = m.outline_of(iter(g.splitlines(True)))
    check("object: front view of all layers, supports apart, no skirt and no purge line; many layers = fewer bands, all layers counted",
          o["layers"] == 500 and o["top"] == 100 and len(o["rows"]) == 240 and o["wide"] == 120 and o["rows"][0][2:] == [[0, 40], [80, 20]] and o["rows"][-1][2:] == [[0, 120], []]
          and o["rows"][0][0] == 0 and all(a[1] == b[0] for a, b in zip(o["rows"], o["rows"][1:])), (o["layers"], o["wide"], len(o["rows"]), o["rows"][0], o["rows"][-1]))
    # binary G-code: stored, zlib and packed blocks (heatshrink written here with literals and one copy)
    text = "G1 X10.5 Y2 E1\n;TYPE:Custom\nG1 X3\n"
    lits = "".join("1" + format(b, "08b") for b in b"abc") + "0" + format(2, "012b") + format(5, "04b")
    shrunk = int(lits.ljust(-(-len(lits) // 8) * 8, "0"), 2).to_bytes(-(-len(lits) // 8), "big")
    half = lambda a, b: a | b << 4
    packed = bytes([255, 255, 251, 255, 255, 247, half(13, 1), half(14, 7), half(12, 12)])
    block = lambda kind, comp, data, raw, enc=0: struct.pack("<HHI", kind, comp, len(raw)) + (struct.pack("<I", len(data)) if comp else b"") + struct.pack("<H", enc) + data + b"\0" * 4
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "a.bgcode").write_bytes(b"GCDE" + struct.pack("<IH", 1, 1) + block(2, 0, b"x=1", b"x=1") + block(1, 0, text[:9].encode(), text[:9]) + block(1, 1, zlib.compress(text[9:].encode()), text[9:])
                                      + block(1, 0, packed, packed, 2))
        got = "".join(ln.rstrip("\n") + "\n" for ln in m.print_lines(td / "a.bgcode") if ln.strip())
        check("binary G-code: blocks, a line across two blocks, MeatPack, heatshrink", got == text + "G1 X7\n" and m.heatshrink_decode(shrunk, 9, 12) == b"abcabcabc", (got, m.heatshrink_decode(shrunk, 9, 12)))
        keep = (m.DATA_DIR, m.CALIB_DIR, m.SLICE_DIR, m.prusalink_get, m.prusalink_request, m.PRUSALINK_FILE, m.user_setting, m.WATCH_DIR, m.link_status)
        run = td / "20270101_000000"
        run.mkdir()
        calls, mode, job = [], ["off"], {"file": {"display_name": "part.gcode", "name": "PART~1.GCO", "size": len(g.encode()), "refs": {"download": "/usb/PART~1.GCO"}}}
        warm = {"file": "part.gcode", "state": "PRINTING", "progress_pct": 0, "nozzle": 170, "nozzle_target": 170, "z_mm": 0.2}
        state = lambda p: (run / "state.json").write_text(json.dumps({"running": True, "heartbeat": time.time(), "print": p}))
        result = lambda: (m.outline_main(run), json.loads((run / "outline.json").read_text()))[1]

        class Answer:
            """Printer that sends the file in pieces."""
            def __init__(self, data):
                self.data = data

            def read(self, n):
                a, self.data = self.data[:n], self.data[n:]
                return a

        def request(method, path, data=None, headers=None, timeout=5, sink=None):
            calls.append((method, path))
            return sink(Answer(g.encode()[:sent[0]])), 200
        sent = [None]
        try:
            m.DATA_DIR = m.CALIB_DIR = m.SLICE_DIR = td
            m.PRUSALINK_FILE = td / "none.json"
            m.prusalink_get, m.prusalink_request = (lambda path, timeout=5: job), request
            m.user_setting = lambda s, k: mode[0] if (s, k) == ("page", "fetch") else keep[6](s, k)
            state(warm)
            off = result()
            mode[0] = "warmup"
            fetched = result()
            sent[0] = 1000
            short = result()
            sent[0] = None
            state({**warm, "nozzle": 264, "nozzle_target": 265})
            late = result()
            check("printed file: fetched once from the printer during the warm-up only, not when switched off or begun; an incomplete file is not used, nothing is left over",
                  off["state"] == "none" and "switched off" in off["why"] and fetched["state"] == "ok" and fetched["source"] == "printer" and fetched["layers"] == 500 and short["state"] == "none"
                  and "incomplete" in short["why"] and "begun" in late["why"] and calls == [("GET", "/usb/PART~1.GCO")] * 2 and not (run / "print.tmp").exists(), (off, short, late, calls))
            other = td / "elsewhere"
            other.mkdir()
            (td / "part.gcode").write_text("old version")
            (other / "part.gcode").write_bytes(g.encode())
            m.sent_files("part.gcode", other / "part.gcode")
            n = len(calls)
            here = result()
            check("printed file: the copy on this PC is used, an older one with another size is not", here["source"] == "this PC" and here["layers"] == 500 and len(calls) == n, here.get("why"))
            rows = lambda *z, pct=0: (run / "frames.jsonl").write_text("".join(json.dumps({"state": "PRINTING", "z_mm": v, "progress_pct": pct}) + "\n" for v in z))
            obj = lambda p: m.print_object(run, {"print": p})["layer"]
            rows(15.0, -0.1, 0.2)
            before = obj(warm)
            first = obj({**warm, "nozzle": 264, "nozzle_target": 265})
            rows(50.4, 50.0, 50.2, pct=48)
            mid, pause = obj({**warm, "progress_pct": 48}), obj({"state": "PAUSED", "progress_pct": 48})
            check("layer counter: 0 during the warm-up, lift of the nozzle ignored, right during a pause and at the end", (before, first, mid, pause, obj({"state": "FINISHED"})) == (0, 1, 250, 250, 500), (before, first, mid, pause))
            m.WATCH_DIR, m.link_status = td, lambda: {"state": "PRINTING"}
            n = len(calls)
            try:
                m.fetch_test()
                busy = ""
            except ValueError as e:
                busy = str(e)
            check("download test: refused while a print runs", "idle" in busy and len(calls) == n, busy)
        finally:
            m.DATA_DIR, m.CALIB_DIR, m.SLICE_DIR, m.prusalink_get, m.prusalink_request, m.PRUSALINK_FILE, m.user_setting, m.WATCH_DIR, m.link_status = keep
            m.OUTLINE_CACHE.clear()


def offline_v2713():
    """v2.7.13: the nozzle of the vase waits for the real start."""
    h = m.page_html()
    h = h.decode("utf-8") if isinstance(h, bytes) else h
    check("live page: the nozzle of the vase only moves when the print has really started",
          "busy=live&&started(P)" in h and "p.progress_pct>0||p.nozzle_target>=180" in h)


def offline_v2712():
    """v2.7.12: fixed scales in the temperature chart, chamber on the right."""
    h = m.page_html()
    h = h.decode("utf-8") if isinstance(h, bytes) else h
    check("live page: fixed scales, 0 to 400 left, 0 to 60 right for the chamber",
          "LEFT=400,RIGHT=60" in h and 'id="yr"' in h and 'k==="chamber"?RIGHT:LEFT' in h and "top=Math.ceil" not in h)


def offline_v2711():
    """v2.7.11: shrinkage test printed with the compensation of the preset."""
    fx, fz = 100 / 99.6, 100 / 99.8
    c = [round(140 * fx, 3), round(20 * fx, 3), round(140 * fx, 3), round(20 * fx, 3), 120.2, 20.0, 20.0, round(15 * fx, 3), round(15 * fx, 3)]
    wall = 0.06  # constant error of the walls: must drop out
    real = lambda xy, z: [round(v * (1 - xy / 100) + wall, 4) for v in c[:4]] + [round(v * (1 - z / 100), 4) for v in c[4:7]] + [round(v * (1 - xy / 100) + wall, 4) for v in c[7:]]
    a = m.shrinkage_from(real(0.4, 0.2), 140, 120, c)[1]
    b = m.shrinkage_from(real(0.55, 0.1), 140, 120, c)[1]
    old = m.shrinkage_from(real(0.55, 0.1), 140, 120)[0]
    d = m.shrinkage_from([v for i, v in enumerate(real(0.5, 0)) if i not in (4, 5, 6)], 140, 0, [v for i, v in enumerate(c) if i not in (4, 5, 6)])[1]
    k = ("filament_shrinkage_compensation_xy", "filament_shrinkage_compensation_z")
    check("shrinkage with compensation on: the full value comes out, not the rest; wall error and whole layers drop out; also without the tall post",
          [a[x] for x in k] == ["0.4%", "0.2%"] and [b[x] for x in k] == ["0.55%", "0.1%"] and abs(old[0]["shrinkage_pct"] - 0.15) < 0.011 and d == {k[0]: "0.5%"}, (a, b, old, d))


def offline_v2710():
    """v2.7.10: chamber temperature and filtration fan from the printer's own metrics."""
    import socket, tempfile
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    p = m.PrinterMetrics(port)
    taken = p.open()
    s.close()
    ok = p.open() and p.open()
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    out.sendto(b"<14>1 - x buddy - - - msg=1,tm=2,v=4 pos_x v=1.0 5\nchamber_temp v=48.250000 12\nxbe_fan,fan=1 pwm=80i,rpm=1500i 3\nxbe_fan,fan=3 pwm=128i,rpm=2710i 4\nchamber_ttemp v=nan 1", ("127.0.0.1", port))
    for _ in range(100):
        if p.values():
            break
        time.sleep(0.02)
    got = p.values()
    p.seen["chamber"] = (time.monotonic() - 60, 48.25)
    old = p.values()
    p.close()
    again = m.PrinterMetrics(port)
    free = again.open()
    again.close()
    check("printer metrics: chamber and filtration fan are read, no number = left out, old values are dropped, a used port is left alone and given back at the end",
          taken is False and ok and got == {"chamber": 48.25, "fan_filter": 2710.0} and old == {"fan_filter": 2710.0} and free and p.values() == {}, (taken, ok, got, old, free))
    link = lambda name, state="PRINTING": {"state": state, "nozzle": {"temp": 260, "target": 260}, "job": {"file": name}}
    v = m.watch_values(link("a.gcode"), None, {"chamber": 48.2, "fan_filter": 2700.0})
    w = m.watch_values(link("a.gcode"))

    class Fake:
        log = []
        open = lambda self: self.log.append("open") or True
        close = lambda self: self.log.append("close")
        values = lambda self: {"chamber": 50.0}
        nozzle = lambda self: None
        new_way = lambda self: []

    class Cam:
        poll = kill = lambda self: None
    res = []
    for name in ("part.gcode", "flow_test_17.gcode"):
        clock, Fake.log = [1000.0], []
        def sleep(x):
            clock[0] += 1
        st = m.watch_loop(m.Path(tempfile.mkdtemp()), 10, lambda i, put: Cam(), lambda: link(name) if clock[0] < 1030 else link(name, "FINISHED"), lambda: clock[0], sleep, Fake())
        res.append(("open" in Fake.log, Fake.log[-1], st.get("metrics")))
    check("printer metrics: merged into the values; the port is taken only during a print and never during a PrusaPATuner test", v["chamber"] == 48.2 and v["fan_filter"] == 2700 and w["chamber"] is None
          and w["fan_filter"] is None and res == [(True, "close", "on"), (False, "close", None)], (v, res))


def offline_v279():
    """v2.7.9: shrinkage compensation for slices without the window."""
    import tempfile, zipfile
    d = m.Path(tempfile.mkdtemp())
    F = lambda xy, z: {"filament_shrinkage_compensation_xy": xy, "filament_shrinkage_compensation_z": z}
    f = [m.shrink_factors(x) for x in ({}, F("0%", "0%"), F("0.4%", "0.2%"), F("0.4%,0.4%", "0%,0%"), F("0.4%,0.3%", "0%,0%"))]
    check("shrinkage: PrusaSlicer's formula; none without a value or when the filaments differ", f[0] == f[1] == f[4] == (1, 1)
          and abs(f[2][0] - 100 / 99.6) < 1e-12 and abs(f[2][1] - 100 / 99.8) < 1e-12 and f[3] == (100 / 99.6, 1), f)
    def box(x0, y0, z0, a, h):
        p = [(x0 + a * i, y0 + a * j, z0 + h * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        return [(p[i], p[j], p[k]) for i, j, k in ((0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5))]
    def dims(tris):
        return [(round(min(p[a] for t in tris for p in t), 3), round(max(p[a] for t in tris for p in t), 3)) for a in range(3)]
    m.write_plate_3mf(d / "a.3mf", [("one", box(0, 0, 0, 20, 10)), ("two", box(0, 0, 0, 50, 5))], [(0, 30, 40), (1, 100, 100), (0, 200, 10)], {"layer_height": "0.2"})
    out, info = m.shrink_model("x", d / "a.3mf", F("10%", "20%"), d / "t" if (d / "t").mkdir() is None else None)
    got = [dims(i["triangles"]) for i in m.read_3mf(out)]
    same = m.shrink_model("x", d / "a.3mf", F("0%", "0%"), d)
    check("shrinkage 3mf: every object grows around its own middle and from the bed, the rest of the file stays, 0 % leaves the file alone", info == {"xy_pct": 10.0, "z_pct": 20.0}
          and got[0] == [(28.889, 51.111), (38.889, 61.111), (0, 12.5)] and got[1] == [(97.222, 152.778), (97.222, 152.778), (0, 6.25)] and got[2][0] == (198.889, 221.111)
          and zipfile.ZipFile(out).read("Metadata/Slic3r_PE.config") == zipfile.ZipFile(d / "a.3mf").read("Metadata/Slic3r_PE.config") and same == (d / "a.3mf", None), (info, got, same))
    m.write_stl(d / "b.stl", box(5, 5, 0, 100, 5))
    out, _ = m.shrink_model("x", d / "b.stl", F("0.4%", "0.4%"), d / "t")
    s = dims(m.read_stl(out))
    (d / "g.gcode").write_bytes(b"G1 X1\n; filament_shrinkage_compensation_xy = 0%\r\n; filament_shrinkage_compensation_z = 0%\n; x = 0%\n")
    m.shrink_restore(d / "g.gcode", F("0.4%", "0.3%"))
    g = (d / "g.gcode").read_bytes()
    check("shrinkage stl: 100 mm become 100.402 mm; the G-code names the real values", abs(s[0][1] - s[0][0] - 100.402) < 0.002 and abs(s[2][1] - 5.02) < 0.001
          and g == b"G1 X1\n; filament_shrinkage_compensation_xy = 0.4%\r\n; filament_shrinkage_compensation_z = 0.3%\n; x = 0%\n", (s, g))


def offline_v278():
    """v2.7.8: the page shows only a new picture."""
    import os, tempfile
    d = m.Path(tempfile.mkdtemp())
    run = {"running": True, "interval_s": 10}
    none = m.live_picture(d, run)
    (d / "live.jpg").write_bytes(b"x")
    new, over = m.live_picture(d, run), m.live_picture(d, {**run, "running": False})
    os.utime(d / "live.jpg", (time.time() - 40,) * 2)
    old, slow = m.live_picture(d, run), m.live_picture(d, {**run, "interval_s": 60})
    check("live page: no picture before the first one, new = shown, 40 s old = not shown (but fine at one picture per minute), never after the end", none is None and new["fresh"]
          and not over["fresh"] and not old["fresh"] and slow["fresh"] and old["id"] != new["id"], (none, new, over, old, slow))


def offline_v277():
    """v2.7.7: the printer's values are kept for the page and its curves."""
    import tempfile
    link = {"state": "PRINTING", "nozzle": {"temp": 259.8, "target": 260.0}, "bed": {"temp": 99.9, "target": 100.0}, "z_mm": 1.2, "speed_pct": 100, "flow_pct": 95,
            "fans_rpm": {"hotend": 5200, "print": 0}, "job": {"progress_pct": 12.0, "time_printing_s": 600, "time_remaining_s": 3000, "file": "a.bgcode"}}
    v = m.watch_values(link)
    end = m.watch_values({"state": "FINISHED"}, v)
    warm = m.watch_values({**link, "chamber": {"temp": 48.5, "target": 50}})
    check("values: temperatures, fans, speed, flow and times; not reported = None; file and elapsed time stay after the end", v["nozzle"] == 259.8 and v["bed_target"] == 100.0
          and v["chamber"] is None and warm["chamber"] == 48.5 and warm["chamber_target"] == 50 and v["fan_hotend"] == 5200 and v["fan_print"] == 0 and v["elapsed_s"] == 600
          and end["file"] == "a.bgcode" and end["elapsed_s"] == 600 and end["nozzle"] is None and end["remaining_s"] is None, (v, end))
    f, clock = m.Path(tempfile.mkdtemp()), [1000.0]

    class Cam:
        poll = kill = lambda self: None

    def sleep(x):
        clock[0] += 1
    m.watch_loop(f, 10, lambda i, put: Cam(), lambda: link if clock[0] < 1300 else {"state": "FINISHED"}, lambda: clock[0], sleep)
    rows = m.read_jsonl(f / "values.jsonl")
    check("values: one line every 15 s, also without a camera picture; curves are thinned with first and last value", 25 <= len(rows) <= 34 and rows[0]["nozzle"] == 259.8
          and rows[-1]["nozzle"] is None and m.thin(list(range(1000)), 10)[0] == 0 and m.thin(list(range(1000)), 10)[-1] == 999 and len(m.thin(list(range(1000)), 10)) == 10
          and m.thin([1, 2], 10) == [1, 2], (len(rows), rows[:1], rows[-1:]))


def offline_v276():
    """v2.7.6: last picture after the print, time-lapse, phone message, verdicts and limit advice, live page."""
    import json, tempfile, threading, urllib.error, urllib.request
    from http.server import BaseHTTPRequestHandler, HTTPServer
    d = m.Path(tempfile.mkdtemp())
    keep = (m.USER_INI_FILE, m.WATCH_DIR, m.show_notification, m.find_ffmpeg)
    try:
        m.USER_INI_FILE, m.WATCH_DIR, m.show_notification = d / "slicemate.ini", d / "watch", lambda a, b: True
        # the camera is lost at the end of the print: the watcher waits for one more picture, but not forever
        for name, back in (("back", 80), ("never", 9999)):
            f, clock, cams = d / name, [1000.0], []
            f.mkdir()

            class Cam:
                dead = False
                poll = lambda self: 1 if self.dead else None
                kill = lambda self: setattr(self, "dead", True)

                def __init__(self, put):
                    self.put = put
                    cams.append(self)

            def sleep(x):
                clock[0] += 1
                t = clock[0] - 1000
                if cams and not cams[-1].dead and t % 10 == 0:
                    if 95 <= t < 100 + back:
                        cams[-1].dead = True
                    else:
                        cams[-1].put(b"\xff\xd8x\xff\xd9")
            st = m.watch_loop(f, 10, lambda i, put: Cam(put), lambda: {"state": "PRINTING" if clock[0] < 1100 else "FINISHED"}, lambda: clock[0], sleep)
            last = m.read_jsonl(f / "frames.jsonl")[-1]
            check(f"watcher: camera lost at the end ({name}): waits for a picture of the finished part, but not longer than allowed", st["ended"] == "print over (FINISHED)"
                  and ((last["state"] == "FINISHED" and clock[0] < 1220) if name == "back" else clock[0] - 1100 <= m.WATCH_TAIL_MAX_S + 10), (st, last, clock))
        # time-lapse
        row = lambda i, s, z: {"frame": f"f{i}.jpg", "state": s, "z_mm": z}
        warm = [row(i, "PRINTING", z) for i, z in enumerate([10] * 20 + [40, 0.3, 5, -0.1, 0.1, 40])]
        rows = warm + [row(100 + i, "PRINTING", 0.2 + i * 0.05) for i in range(3000)] + [row(9999, "FINISHED", 150)]
        pick, fps = m.timelapse_pick(rows)
        few, slow = m.timelapse_pick(rows[:26] + rows[26:86])
        check("time-lapse: the warm-up is left out, at most 40 s, first and last picture kept, a short print is shown slower", pick[0]["frame"] == "f100.jpg"
              and pick[-1]["frame"] == "f9999.jpg" and len(pick) == 1000 and fps == 25 and len(few) == 60 and slow == 6 and m.timelapse_pick([])[0] == [], (pick[0], len(pick), fps, len(few), slow))
        run = m.WATCH_DIR / "20260101_100000"
        run.mkdir(parents=True)
        (run / "state.json").write_text(json.dumps({"running": False, "ended": "print over", "frames": 3, "print": {"file": "<b>x</b>.gcode", "z_mm": 3}}))
        (run / "live.jpg").write_bytes(b"\xff\xd8live\xff\xd9")
        check("time-lapse: too few pictures are reported", not m.timelapse(run, [m.TIMELAPSE_CPU])["ok"])
        # phone, with a small server on this PC in place of ntfy
        got = []

        class Ntfy(BaseHTTPRequestHandler):
            def do_PUT(self):
                got.append((self.path, dict(self.headers), self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200 if len(got) < 4 else 429)
                self.end_headers()
            log_message = lambda self, *a: None
        srv = HTTPServer(("127.0.0.1", 0), Ntfy)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        off = m.phone_send("a", "b")
        ini = f"[phone]\nserver = http://127.0.0.1:{srv.server_address[1]}/\ntopic = my-topic_1\n"
        m.USER_INI_FILE.write_text(ini)
        one = m.phone_send("Title \u00fc\nX", "Z 5 mm", run / "live.jpg")
        two = m.phone_send("T", "Gr\u00fc\u00dfe", None)
        m.USER_INI_FILE.write_text(ini + "picture = off\n")
        three = m.phone_send("T", "x", run / "live.jpg")
        four = m.phone_send("T", "x")
        srv.shutdown()
        srv.server_close()
        five = m.phone_send("T", "x")
        m.USER_INI_FILE.write_text("[phone]\ntopic = a/b?c\n")
        six = m.phone_send("T", "x")
        check("phone: off without a topic, message with and without picture, header without line breaks, errors never show the topic", off == "off" and one == two == three == "sent"
              and got[0][0] == "/my-topic_1" and got[0][2] == b"\xff\xd8live\xff\xd9" and got[0][1]["Message"] == "Z 5 mm" and got[0][1]["Title"] == "Title ? X"
              and got[1][2] == "Gr\u00fc\u00dfe".encode() and got[2][2] == b"x" and all(x.startswith("error") and "my-topic" not in x for x in (four, five, six)), (off, one, two, three, four, five, six, got[:1]))
        # verdicts
        m.USER_INI_FILE.unlink()
        al = [{"time": "10:00", "z_mm": 1, "score": 0.4, "level": 0.3, "frame": "frame_00001.jpg"}, {"time": "10:20", "z_mm": 2, "score": 0.6, "level": 0.5, "frame": "frame_00002.jpg"}]
        (run / "inspect.json").write_text(json.dumps({"running": False, "alarms": al, "limit": 0.25, "highest": 0.6}))
        (run / "inspect.jsonl").write_text("".join(json.dumps({"frame": f"frame_{i:05d}.jpg", "score": v}) + "\n" for i, v in enumerate([0.1, 0.2, 0.15, 0.18, 0.22])) + '{"half')
        (run / "frame_00001.jpg").write_bytes(b"one")
        none = m.limit_advice()
        a = m.print_watch("false_alarm", alarm=1)
        b = m.print_watch("real")
        c = m.feedback("missed")
        again = m.feedback("real", 1)
        bad = 0
        for x in (("real", 9), ("false", "x"), ("nonsense", None), ("real", 0)):
            try:
                m.feedback(*x)
            except (ValueError, TypeError):
                bad += 1
        check("verdicts: saved with the picture, advice between false and real, a changed verdict replaces the old one, a contradiction is told, wrong input refused",
              none["suggested"] is None and none["note"] == "no verdicts yet" and a["limit_advice"]["suggested"] == 0.33 and b["limit_advice"]["suggested"] == 0.4 and b["alarm"] == 2
              and "cannot separate" in c["limit_advice"]["note"] and again["limit_advice"]["suggested"] == 0.16 and again["limit_advice"]["verdicts"] == {"real": 2, "false": 0, "missed": 1}
              and bad == 4 and (m.WATCH_DIR / "feedback" / "20260101_100000_frame_00001_false.jpg").read_bytes() == b"one", (none, a, b, c, again, bad))
        # live page
        s = m.page_server(0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{s.server_address[1]}"

        def ask(path, head=None, data=None):
            req = urllib.request.Request(base + path, data=data, headers=head or {})
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                return e.code, b""
        page, info, pic = ask("/"), json.loads(ask("/data")[1]), ask("/live.jpg?1")
        out = [ask("/../slicemate.ini")[0], ask("/alarm/1")[0], ask("/alarm/..")[0], ask("/data", {"Host": "evil.example"})[0], ask("/feedback", {}, b"{}")[0],
               ask("/quit", {"Host": "evil.example", "X-SliceMate": "1"}, b"{}")[0]]
        head = {"X-SliceMate": "1"}
        good = json.loads(ask("/feedback", head, b'{"verdict": "false", "alarm": 2}')[1])
        wrong = [json.loads(ask("/feedback", head, x)[1])["ok"] for x in (b'{"verdict": "x"}', b"[]", b"no json", b'{"verdict": "real", "alarm": [1]}')]
        after = json.loads(ask("/data")[1])
        ask("/quit", head, b"{}")
        s.shutdown()
        s.server_close()
        check("live page: page, data and picture; other files, foreign hosts and requests without the header are refused; verdict buttons work", page[0] == 200 and b"SliceMate live" in page[1]
              and info["run"] == run.name and [x["v"] for x in info["scores"]] == [0.1, 0.2, 0.15, 0.18, 0.22] and info["history"] == [] and pic == (200, b"\xff\xd8live\xff\xd9") and out == [404, 404, 404, 403, 403, 403]
              and good["ok"] and wrong == [False] * 4 and after["verdicts"] == {"1": "real", "2": "false"} and s.leave is True and "topic" not in json.dumps(info["phone"]), (out, good, wrong, after["verdicts"]))
    finally:
        m.USER_INI_FILE, m.WATCH_DIR, m.show_notification, m.find_ffmpeg = keep


def offline_v274():
    """v2.7.4: slicemate.ini and the choice of the graphics card; the print watcher with a simulated camera and printer."""
    import json, tempfile
    d = m.Path(tempfile.mkdtemp())
    keep = (m.USER_INI_FILE, m.WATCH_DIR, m.camera_url, m.find_ffmpeg)
    cards = [{"index": 0, "name": "Radeon Pro 570X", "memory_gb": 4.0}, {"index": 1, "name": "NVIDIA GeForce RTX 3080", "memory_gb": 10.0}]
    try:
        m.USER_INI_FILE, m.WATCH_DIR = d / "slicemate.ini", d / "watch"
        a = m.gpu_choice(cards)
        picks = {}
        for v in ("rtx", "off", "Arc", "PRIMARY", ""):
            m.USER_INI_FILE.write_text(f"\ufeff[gpu]\ncard = {v}  ; comment\n", encoding="utf-8")
            picks[v] = m.gpu_choice(cards)
        check("slicemate.ini: primary card by default, part of a name, off, unknown name = processor with a note", a["card"]["index"] == 0
              and picks["rtx"]["card"]["index"] == 1 and picks["off"]["card"] is None and picks["Arc"]["card"] is None and "570X" in picks["Arc"]["note"]
              and picks["PRIMARY"]["card"]["index"] == 0 and picks[""]["card"]["index"] == 0 and m.gpu_choice([])["card"] is None
              and m.user_setting("watch", "interval") == "10", picks)
        m.USER_INI_FILE.write_text("no section\n")
        bad = 0
        try:
            m.user_setting("gpu", "card")
        except ValueError:
            bad = 1
        m.USER_INI_FILE.unlink()
        pic = lambda n: b"\xff\xd8" + bytes([n]) * 50 + b"\xff\x00\x01\xff\xd9"
        s = b"xx" + pic(1) + pic(2) + pic(3)
        whole, rest = m.jpeg_split(s[:-5])
        more, rest2 = m.jpeg_split(rest + s[-5:])
        check("watcher: a damaged ini is reported, the picture stream is cut at the right places", bad == 1 and whole == [pic(1), pic(2)] and more == [pic(3)]
              and len(rest2) <= 1, (bad, len(whole), len(more)))

        class Cam:
            """Simulated ffmpeg: one picture per interval; ends after 'dies' pictures, hangs after 'hangs'."""
            def __init__(self, put, dies=None, hangs=None):
                self.put, self.n, self.next, self.dies, self.hangs, self.dead = put, 0, clock[0], dies, hangs, False
                cams.append(self)

            def poll(self):
                return 1 if self.dead else None

            def kill(self):
                self.dead = True

            def tick(self):
                if self.dead or clock[0] < self.next or self.n == self.hangs:
                    return
                self.put(pic(self.n % 200))
                self.n += 1
                self.next += 10
                self.dead = self.n == self.dies

        def run(name, states, cam, stop_at=None):
            """Watch a print whose state changes at the given times."""
            clock[0] = 1000.0
            cams.clear()
            f = d / name
            f.mkdir()

            def status():
                state = [v for t, v in states if clock[0] - 1000 >= t][-1]
                if state == "ERR":
                    raise OSError("busy")
                return {"state": state, "z_mm": round((clock[0] - 1000) / 100, 2), "job": {"progress_pct": 5, "file": "part.gcode"} if state == "PRINTING" else {}}

            def sleep(x):
                clock[0] += 1
                if cams:
                    cams[-1].tick()
                if stop_at and clock[0] - 1000 > stop_at:
                    (f / "stop").write_text("")
            st = m.watch_loop(f, 10, lambda i, put: cam(put), status, lambda: clock[0], sleep)
            return f, st, [json.loads(x) for x in (f / "frames.jsonl").read_text().splitlines()]
        clock, cams = [0.0], []
        f, st, rows = run("a", [(0, "IDLE"), (30, "PRINTING"), (100, "ERR"), (130, "ATTENTION"), (150, "PRINTING"), (300, "FINISHED")], lambda put: Cam(put, dies=8))
        check("watcher: frames with state and Z until the print is over, camera reopened after a drop, status errors survived", st["ended"] == "print over (FINISHED)"
              and not st["running"] and st["reconnects"] >= 2 and st["status_errors"] >= 3 and st["frames"] == len(rows) == len(list(f.glob("frame_*.jpg"))) >= 25
              and rows[0]["state"] == "IDLE" and rows[10]["state"] == "PRINTING" and rows[10]["z_mm"] > 0.5 and rows[-1]["state"] == "FINISHED"
              and st["print"]["file"] == "part.gcode" and (f / "live.jpg").read_bytes() == (f / rows[-1]["frame"]).read_bytes()
              and not list(f.glob("*.tmp")) and json.loads((f / "state.json").read_text())["ended"] == st["ended"], (st, rows[-1:]))
        f2, st2, _ = run("b", [(0, "PRINTING")], lambda put: Cam(put, hangs=3), stop_at=200)
        f3, st3, _ = run("c", [(0, "IDLE")], lambda put: Cam(put))
        old, m.WATCH_MAX_MB = m.WATCH_MAX_MB, 0.0002
        f4, st4, rows4 = run("e", [(0, "PRINTING"), (200, "STOPPED")], lambda put: Cam(put))
        m.WATCH_MAX_MB = old
        check("watcher: a hanging stream is reopened, the stop file ends it, no print = it gives up, the size limit keeps only the live picture",
              st2["ended"] == "stopped by the user" and st2["reconnects"] >= 2 and "no print started" in st3["ended"] and cams[-1].dead
              and len(rows4) < 6 and "only live.jpg" in st4["note"] and st4["ended"] == "print over (STOPPED)", (st2, st3, st4))
        none = m.print_watch()
        r = m.WATCH_DIR / "20260101_000000"
        r.mkdir(parents=True)
        (r / "state.json").write_text(json.dumps({"running": True, "heartbeat": time.time() - 999, "frames": 7, "mb": 1.5}))
        dead = m.print_watch()
        (r / "state.json").write_text(json.dumps({"running": True, "heartbeat": time.time() + 60, "frames": 7, "mb": 1.5}))
        real_page, m.page_start = m.page_start, lambda flags: "off"  # no page and no browser in a test
        twice = m.print_watch("start")
        m.page_start = real_page
        (r / "state.json").write_text(json.dumps({"running": False, "ended": "x", "frames": 7, "mb": 1.5}))
        idle = m.print_watch("stop")
        m.camera_url, m.find_ffmpeg = (lambda: "rtsp://x/live"), (lambda: "ffmpeg")
        errs = 0
        for a in (("start", 0), ("start", "abc"), ("start", 999), ("pause", None)):
            try:
                m.print_watch(*a)
            except ValueError:
                errs += 1
        check("watcher tool: a dead watcher is recognised, never two at once, wrong values are refused before anything starts", none["running"] is False
              and dead["running"] is False and "without a word" in dead["ended"] and dead["frames"] == 7 and twice["already_running"] is True
              and idle["note"] == "no watcher is running" and errs == 4 and len(list(m.WATCH_DIR.glob("*/"))) == 1, (none, dead, twice, idle, errs))
    finally:
        m.USER_INI_FILE, m.WATCH_DIR, m.camera_url, m.find_ffmpeg = keep


def offline_calib_finish():
    """Guided calibration tools: status texts, session choice, start G-code line, before / after, new preset
    only with confirm and only after a good control print (slicing and PrusaSlicer's CLI are simulated)."""
    import json, os, tempfile
    d = m.Path(tempfile.mkdtemp())
    hf, plain = m.add_pressure_advance('"M572 S{if nozzle_diameter[0]==0.6}0.018{else}0{endif} ; x\\n\\nM142 S36"', 0.023, 0.6, True)[0], \
        m.add_pressure_advance("M572 S0", 0.02, 0.4)[0]
    line = "{if nozzle_diameter[filament_extruder_id]==0.6 and nozzle_high_flow[filament_extruder_id]}M572 S0.023{endif} ; SliceMate calibration"
    check("calib finish: own line at the end, the preset's text stays", hf == '"M572 S{if nozzle_diameter[0]==0.6}0.018{else}0{endif} ; x\\n\\nM142 S36\\n' + line + '"'
          and plain == '"M572 S0\\n{if nozzle_diameter[filament_extruder_id]==0.4}M572 S0.02{endif} ; SliceMate calibration"', (hf, plain))
    again = m.add_pressure_advance(hf, 0.03, 0.6, True)[0]
    other = m.add_pressure_advance(hf, 0.04, 0.4, False)[0]
    check("calib finish: same nozzle replaced, another nozzle added, empty start G-code", again == hf.replace("S0.023{", "S0.03{")
          and other.count("SliceMate") == 2 and "==0.4 and !nozzle_high_flow" in other and m.add_pressure_advance('""', 0.02, 0.4)[0].startswith('"{if'), (again, other))
    prusa = ('"{if printer_notes!~/.*(MK4IS|COREONE).*/}\\nM900 K{if nozzle_diameter[filament_extruder_id]==0.6}0.03{else}0{endif}\\n{else}\\nM572 S'
             '{if nozzle_diameter[filament_extruder_id]==0.4}0.03{elsif nozzle_diameter[filament_extruder_id]==0.6}0.019{else}0{endif} ; PA\\n{endif}\\nM142 S36"')
    pa = lambda g, noz, hf_="1": m.active_pressure_advance("x.ini", {"start_filament_gcode": g, "nozzle_diameter": noz, "nozzle_high_flow": hf_})
    cal = m.add_pressure_advance(prusa, 0.023, 0.6, True)[0]
    got = [pa(prusa, "0.4"), pa(prusa, "0.6"), pa(prusa, "0.8"), pa(cal, "0.6"), pa(cal, "0.6", "0"), pa(cal, "0.4"), pa('"M572 S0.02 ; x"', "0.4"), pa('"M1"', "0.4")]
    check("calib tools: current pressure advance read from the preset text", got == [0.03, 0.019, 0, 0.023, 0.019, 0.03, 0.02, None], got)
    got = [m.pressure_range(*x) for x in ((0.4,), (0.6, 0.019), (0.25, 0.1), (0.8,), (0.4, 0.09))]
    check("calib tools: pressure advance range fits the nozzle, wider for a high current value", got == [(0, 0.06, 0.005), (0, 0.039, 0.003), (0, 0.18, 0.015),
          (0, 0.026, 0.002), (0, 0.182, 0.014)] and all(len(m._steps(*x, "x")) in (13, 14) for x in got), got)
    for sub in ("vendor", "filament"):
        (d / "ps" / sub).mkdir(parents=True)
    mine = d / "ps" / "filament" / "Test PLA.ini"
    text = ('filament_notes = "old\\nnote"\nfilament_type = PLA\ninherits = \ntemperature = 215\nfirst_layer_temperature = 220\n'
            'filament_max_volumetric_speed = 24\nstart_filament_gcode = "M572 S0.02"\n')
    mine.write_text(text)
    cfg = d / "base.ini"
    cfg.write_text(text + 'filament_settings_id = "Test PLA"\nnozzle_diameter = 0.6\nnozzle_high_flow = 1\n')
    keep = (m.CALIB_DIR, m.calibration_build, m.validate_ini, m.calib_control, m.CALIB_KIND)
    m.CALIB_KIND = {}
    m.CALIB_DIR, seen, good = d / "calibration", [], [True]
    m.validate_ini = lambda p, e=None, **k: {"ok": True, "checked": len(e)}

    def build(kind, config=None, found=None, **kw):
        f = m.CALIB_DIR / f"{kind}.gcode"
        steps = [{"value": v, "z_from": 4 + 5 * i, "z_to": 9 + 5 * i} for i, v in enumerate([225, 220, 215] if kind == "temperature" else [0.02, 0.022, 0.024])]
        m.Path(str(f) + ".json").write_text(json.dumps({"kind": kind, "filament": "Test PLA", "nozzle_mm": 0.6, "steps": steps}))
        return {"ok": True, "file": str(f)}
    m.calibration_build = build
    m.calib_control = lambda s, new, want: seen.append((new["start_filament_gcode"], want)) or {"ok": good[0], "error": "x", "control_print": "c.gcode"}
    try:
        v0 = m.calibration_cycle()
        v1 = m.calibration_cycle("start", "quick", str(cfg), base_dir=str(d / "ps"))
        v2 = m.calibration_cycle("build")
        v3 = m.calibration_result(z=12)
        check("calib tools: status without a session, start, build with reading help, result", v0["sessions"] == [] and v1["nozzle"] == "0.6 mm high flow"
              and "why" in v1 and "file" in v2["session"] and "read" in v2["session"] and v3["session"]["progress"] == "1 of 2", (v0, v1, v2, v3))
        kw = {"base_dir": str(d / "ps")}
        early = m.calibration_finish(name="Test PLA calibrated 0.6 HF", **kw)
        m.calibration_cycle("build")
        m.calibration_result(z=12)
        plan = m.calibration_finish(name="Test PLA calibrated 0.6 HF", **kw)
        inplan = m.calibration_finish(**kw)
        check("calib tools: finish is only a plan, unfinished tests named", "pressure_advance" in early["warning"] and plan["needs_confirmation"] and "warning" not in plan
              and plan["name"] == "Test PLA calibrated 0.6 HF" and not seen and len(list((d / "ps" / "filament").iterdir())) == 1
              and [(x["before"], x["after"]) for x in plan["results"]] == [(215.0, 220.0), (24.0, "unchanged"), (None, "unchanged"), (0.02, 0.022)], (early, plan))
        good[0] = False
        no = m.calibration_finish(name="Test PLA calibrated 0.6 HF", confirm=True, **kw)
        check("calib tools: bad control print -> no preset", not no["ok"] and len(list((d / "ps" / "filament").iterdir())) == 1, no)
        good[0] = True
        yes = m.calibration_finish(name="Test PLA calibrated 0.6 HF", confirm=True, **kw)
        new = m.read_config_file(yes["file"])[0]
        check("calib tools: new preset with the results, first layer keeps its distance, notes kept, base untouched", yes["ok"] and new["temperature"] == "220"
              and new["first_layer_temperature"] == "225" and new["filament_max_volumetric_speed"] == "24" and "M572 S0.022{endif}" in new["start_filament_gcode"]
              and new["filament_notes"].startswith('"old\\nCalibration: Partly Calibrated (0.6 mm HF nozzle, ')
              and "\\nnote\\nSliceMate calibration" in new["filament_notes"] and mine.read_text() == text
              and yes["control_print"] == "c.gcode" and m.calibration_cycle()["preset"] == yes["name"], (yes, new))
        # Without a name the existing preset gets the results (v2.8.0).
        keep2 = m.PRESET_DIR, m.PRESET_VERSIONS_DIR, m.slicer_open
        m.PRESET_DIR, m.PRESET_VERSIONS_DIR, is_open = d / "calibration" / "presets", d / "calibration" / "presets" / "versions", [True]
        m.slicer_open = lambda: is_open[0]
        try:
            mine.write_text("# My title\n" + text)
            held = m.calibration_finish(confirm=True, **kw)
            is_open[0], good[0] = False, False
            bad_ctl = m.calibration_finish(confirm=True, **kw)
            same = mine.read_text() == "# My title\n" + text
            good[0] = True
            ins = m.calibration_finish(confirm=True, **kw)
            after, again = mine.read_text(), m.calibration_finish(**kw)
            got = m.read_config_file(mine)[0]
            check("existing preset: finish without a name changes the filament's own preset, no new file; not with PrusaSlicer open or a bad control print",
                  inplan["needs_confirmation"] and inplan["name"] == "Test PLA" and set(inplan["changes"]) == {"temperature", "first_layer_temperature", "pressure_advance"}
                  and held.get("close_prusaslicer") and not bad_ctl["ok"] and same and ins["ok"] and ins["name"] == "Test PLA" and got["temperature"] == "220"
                  and got["first_layer_temperature"] == "225" and "M572 S0.022{endif}" in got["start_filament_gcode"] and after.startswith("# My title\n# generated by")
                  and "Calibration: Partly Calibrated (0.6 mm HF nozzle, " in got["filament_notes"] and got["filament_notes"].startswith('"old\\n')
                  and sorted(f.name for f in (d / "ps" / "filament").iterdir()) == ["Test PLA calibrated 0.6 HF.ini", "Test PLA.ini"]
                  and m.Path(ins["before_kept"]).read_text() == "# My title\n" + text and "nothing to write" in again["note"], (inplan, held, bad_ctl, ins, again))
        finally:
            m.PRESET_DIR, m.PRESET_VERSIONS_DIR, m.slicer_open = keep2
            mine.write_text(text)
        cfg.write_text(cfg.read_text().replace("\ntemperature = 215", "\ntemperature = 225").replace("speed = 24", "speed = 20"))
        m.calibration_cycle("restart", "quick", str(cfg))
        m.calibration_cycle("skip")
        m.calibration_cycle("build")
        m.calibration_result(z=12)
        other = m.calibration_finish("other", **kw)
        check("calib tools: project differs from the saved preset -> the values of the tests count", set(other["taken_from_project"]) ==
              {"temperature", "filament_max_volumetric_speed"} and {k: v["new"] for k, v in other["changes"].items()}
              == {"temperature": "225", "filament_max_volumetric_speed": "20"} and "taken_from_project" not in plan, other)
        start = m.calibration_cycle("start", "pressure_advance", str(cfg), base_dir=str(d / "ps"))
        check("calib tools: one single test; differences to the saved preset shown at the start", [x["test"] for x in start["steps"]] == ["pressure_advance"]
              and set(start["preset_differs"]) == {"temperature", "filament_max_volumetric_speed"}
              and start["preset_differs"]["temperature"] == {"tests": "225", "saved_preset": "215"} and "preset_differs" not in v1, start)
        bad = 0
        for fn in (lambda: m.calibration_cycle("print"), lambda: m.calibration_cycle(filament="PETG"), lambda: m.calibration_finish(name="Test PLA calibrated 0.6 HF", confirm=True, **kw)):
            try:
                fn()
            except ValueError:
                bad += 1
        check("calib tools: unknown action / filament and an existing preset name refused", bad == 3, bad)
    finally:
        m.CALIB_DIR, m.calibration_build, m.validate_ini, m.calib_control, m.CALIB_KIND = keep


def offline_series():
    """Series planner with a fixed clock: the reindeer evening (12 left, 2 per plate, 97 min), night
    without starts, deadlines, needed time per plate, time formats, busy printer, spool."""
    from datetime import datetime
    now = datetime(2026, 12, 23, 23, 55)
    kw = dict(per_plate=2, minutes=97, heatup_min=0, grams=67.3, sleep_from="00:30", sleep_to="07:00", now=now)
    old, m.SPOOL_FILE = m.SPOOL_FILE, m.Path(__file__).with_name("no_such_spools.json")
    try:
        p = m.series_plan(14, done=2, deadline="tomorrow 15:00", **kw)
        hm = [x["start"][-5:] for x in p["schedule"]]
        check("series: 6 plates, one overnight, then from 07:00", p["plates"] == 6 and hm == ["23:55", "07:00", "08:47", "10:34", "12:21", "14:08"]
              and p["finished"].endswith("15:45") and p["filament_g"] == 403.8, p)
        check("series: 45 min late, 12 pieces in time, 88 min per plate would do", not p["in_time"] and p["spare_min"] == -45
              and p["in_time_pieces"] == 12 and p["needed_minutes_per_plate"] == 88, p)
        chk = m.series_plan(14, done=2, deadline="tomorrow 15:00", **{**kw, "minutes": 88})
        check("series: with that time it fits", chk["in_time"], chk["finished"])
        e = m.series_plan(3, **{**kw, "sleep_from": None, "sleep_to": None}, start="2026-12-24 08:00")
        check("series: odd number rounds up, without a night", e["plates"] == 2 and e["schedule"][-1]["pieces_done"] == 3 and e["schedule"][1]["start"][-5:] == "09:47", e)
        st, m.link_status = m.link_status, lambda: {"job": {"time_remaining_s": 3600}}
        try:
            b = m.series_plan(2, after_current=True, **{**kw, "sleep_from": None, "sleep_to": None})
        finally:
            m.link_status = st
        check("series: waits for the running print + change time", b["schedule"][0]["start"][-5:] == "01:05" and "busy" in b["notes"][0], b)
        bad = 0
        for a in (dict(done=14), dict(start="noon"), dict(sleep_from="25:00"), dict(sleep_to=None), dict(sleep_from="07:00")):
            try:
                m.series_plan(14, **{**kw, **a})
            except ValueError:
                bad += 1
        check("series: impossible input refused", bad == 5, bad)
    finally:
        m.SPOOL_FILE = old


def offline_project_open():
    """project_open: plan first, only SliceMate's own copies, nothing launched without confirm; the
    chosen window is used while it exists, else the front one."""
    import os, tempfile
    d = m.Path(tempfile.mkdtemp())
    olds = m.SLICE_DIR, m.launch_prusaslicer, m.Slicer._windows, m.TARGET["pid"], m.text
    m.SLICE_DIR = d / "slices"
    m.SLICE_DIR.mkdir()
    for f in (m.SLICE_DIR / "copy.3mf", d / "other.3mf", m.SLICE_DIR / "x.gcode"):
        f.write_bytes(b"x")
    calls = []
    m.launch_prusaslicer = lambda a, w=0: calls.append(a) or {"ok": False}
    m.Slicer._windows = staticmethod(lambda: [(1, 11), (2, 22)])
    m.text = lambda h: {1: "*mine - PrusaSlicer-2.9.8 based on Slic3r", 2: "copy - PrusaSlicer-2.9.8 based on Slic3r"}[h]
    try:
        p = m.project_open("copy.3mf")
        check("project open: only a plan without confirm, names the open project", p["needs_confirmation"] and "'mine' stays open" in p["note"] and not calls, p)
        bad = 0
        for f in (d / "other.3mf", m.SLICE_DIR / "x.gcode", m.SLICE_DIR / ".." / "other.3mf", "none.3mf"):
            try:
                m.project_open(str(f), True)
            except ValueError:
                bad += 1
        check("project open: other files refused", bad == 4 and not calls, (bad, calls))
        m.TARGET["pid"] = None
        a = m.Slicer._find_main()
        m.select_window("copy")
        b = m.Slicer._find_main()
        m.TARGET["pid"] = 99
        check("project open: front window by default, chosen window, fallback when it is gone", (a, b, m.Slicer._find_main()) == ((1, 11), (2, 22), (1, 11))
              and [w["active"] for w in m.list_windows()] == [True, False])
    finally:
        m.SLICE_DIR, m.launch_prusaslicer, w_, m.TARGET["pid"], m.text = olds
        m.Slicer._windows = staticmethod(w_)


def offline_cost():
    """Cost per print (#41): filament (grams x cost per kg) + electricity (power x time x price);
    the script's PRICE_KWH (user setting 0.339) is the default, Prusa's CORE One power per material
    (PLA 90 W, ASA like ABS 110 W, others 100 W estimate), overrides, no estimate = clean error."""
    import os, tempfile
    d = tempfile.mkdtemp()

    def gc(name, material, cost="19.99", time_txt="1h 27m 28s"):
        """Synthetic export with PrusaSlicer's summary lines and config block."""
        p = os.path.join(d, name)
        lines = ["; generated by PrusaSlicer 2.9.7 (synthetic test)", "G1 X1 Y1", "; filament used [g] = 47.06"]
        if time_txt:
            lines.append(f"; estimated printing time (normal mode) = {time_txt}")
        lines += ["; prusaslicer_config = begin", f"; filament_type = {material}", f"; filament_cost = {cost}",
                  "; prusaslicer_config = end"]
        open(p, "w").write("\n".join(lines) + "\n")
        return p
    check("cost: PRICE_KWH is the user's 33.9 ct", m.PRICE_KWH == 0.339)
    r = m.print_cost(gc("pla.gcode", "PLA"))
    check("cost: PLA print = filament 0.94 + electricity 0.04 (90 W x 1h27m x 0.339)",
          r["filament_cost"] == 0.94 and r["power_w"] == 90 and abs(r["energy_kwh"] - 0.131) < 0.001
          and r["electricity_cost"] == 0.04 and r["total_cost"] == 0.98 and r["price_source"] == "PRICE_KWH in the script", r)
    old = m.PRICE_KWH
    try:
        m.PRICE_KWH = 1.0
        check("cost: changing PRICE_KWH in the script changes the result", m.print_cost(gc("pla2.gcode", "PLA"))["electricity_cost"] == 0.13)
    finally:
        m.PRICE_KWH = old
    a = m.print_cost(gc("asa.gcode", "ASA"))
    p = m.print_cost(gc("petg.gcode", "PETG"))
    check("cost: ASA 110 W (as ABS), PETG 100 W estimate", a["power_w"] == 110 and p["power_w"] == 100
          and "estimate" in p["power_source"], (a["power_source"], p["power_source"]))
    o = m.print_cost(gc("o.gcode", "PLA"), power_w=200, price_kwh=0.5)
    check("cost: power and price given in the call win", o["power_w"] == 200 and o["price_kwh"] == 0.5
          and o["electricity_cost"] == round(200 * 5248 / 3.6e6 * 0.5, 2), o)
    n = m.print_cost(gc("nocost.gcode", "PLA", cost="0"))
    check("cost: no filament_cost in the profile = filament cost unknown, electricity still shown",
          n["filament_cost"] is None and n["electricity_cost"] == 0.04 and "unknown" in n["note"], n)
    try:
        m.print_cost(gc("notime.gcode", "PLA", time_txt=None))
        check("cost: no time estimate refused", False)
    except ValueError:
        check("cost: no time estimate refused", True)


def offline_data_dir():
    """2.4.0: SLICEMATE_DATA moves all user files, starts with the included index and recipes and
    never overwrites; without it everything stays next to the script."""
    import json, os, subprocess, tempfile
    d = os.path.join(tempfile.mkdtemp(), "SliceMate data")
    code = ("import json, slicemate_mcp as m; names = ['INDEX_FILE', 'PRUSALINK_FILE', 'LAYER_DIR', 'PROFILE_DIR', 'SLICE_DIR', "
            "'MODEL_DIR', 'CALIB_DIR', 'SPOOL_FILE', 'PRINTABLES_DIR', 'SNAP_DIR', 'PRESET_CACHE', 'BACKUP_DIR', 'FEEDBACK_FILE', "
            "'SHOT_DIR', 'RECIPE_DIR']; print(json.dumps([[str(getattr(m, n)) for n in names], str(m.MANUAL_FILE), str(m.APP_DIR), "
            "[r['name'] for r in m.Slicer.recipe_list()]]))")

    def run_with(value):
        """Import the server in a fresh process with SLICEMATE_DATA = value (None = not set)."""
        env = {k: v for k, v in os.environ.items() if k not in ("SLICEMATE_DATA", "PRUSALINK_CONFIG")}
        if value is not None:
            env["SLICEMATE_DATA"] = value
        o = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL,
                           cwd=os.path.dirname(os.path.abspath(m.__file__)))
        return json.loads(o.stdout) if o.returncode == 0 else o.stderr
    r = run_with(d)
    check("data folder: all user files there, manual stays with the program", isinstance(r, list)
          and all(p.startswith(d) for p in r[0]) and not r[1].startswith(d), r)
    check("data folder: starts with the included index and recipe", os.path.isfile(os.path.join(d, "settings_index.json"))
          and "strong-part" in r[3], r)
    open(os.path.join(d, "settings_index.json"), "w").write("mine")
    run_with(d)
    check("data folder: existing files are never overwritten", open(os.path.join(d, "settings_index.json")).read() == "mine")
    r = run_with(None)
    check("data folder: default is next to the script", isinstance(r, list) and all(p.startswith(r[2]) for p in r[0]), r)


def offline_cleanup():
    """1.39.1 cleanup: every module-level constant declared in the top blocks (before the first
    function), class constants point to them, the power table is configurable per material, and
    numbers with a decimal comma (regional settings) work everywhere a person types a number."""
    import ast, os, tempfile
    tree = ast.parse(open(m.__file__, encoding="utf-8").read())
    first_def = next(n.lineno for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)))
    late = [ast.unparse(n.targets[0]) for n in tree.body if isinstance(n, ast.Assign) and n.lineno > first_def
            and not any(isinstance(t, ast.Attribute) for t in n.targets)
            and ast.unparse(n.targets[0]) not in ("user32", "kernel32", "gdi32", "(HWND, VP)", "EnumProc", "WndProc", "Move")]
    check("cleanup: all module constants declared at the top (only Win32 bindings and the Move type later)",
          not late, late)
    check("cleanup: class constants come from the top block", m.Slicer.SHOT_DIR is m.SHOT_DIR
          and m.Slicer.MENU_SAFE is m.MENU_SAFE and m.BridgeRule.CELL == m.BRIDGE_CELL)
    check("cleanup: power per material configurable (POWER_W), TPU = FLEX, unknown = POWER_W_OTHER",
          m.print_power_w("PETG")[0] == m.POWER_W["PETG"] and m.print_power_w("TPU")[0] == m.POWER_W["FLEX"]
          and m.print_power_w("XYZ")[0] == m.POWER_W_OTHER and "Prusa figure" in m.print_power_w("PLA")[1]
          and "estimate" in m.print_power_w("PC")[1])
    old = dict(m.POWER_W)
    try:
        m.POWER_W["PLA"] = 77.0
        check("cleanup: a changed POWER_W value is used", m.print_power_w("PLA")[0] == 77.0)
    finally:
        m.POWER_W.clear()
        m.POWER_W.update(old)
    tf = [m.to_float(v) for v in ("0,339", "0.339", "1.234,5", "1,234.5", "15 %", "0,2 mm", 90)]
    check("regional: to_float takes decimal comma and point", tf == [0.339, 0.339, 1234.5, 1234.5, 15.0, 0.2, 90.0], tf)
    try:
        m.to_float("1,2,3", "x")
        check("regional: ambiguous text refused with its name", False)
    except ValueError as e:
        check("regional: ambiguous text refused with its name", str(e).startswith("x:"), e)
    check("regional: dec_point changes one number, never a list", m.dec_point("0,2") == "0.2"
          and m.dec_point("15,5 %") == "15.5%" and m.dec_point("0.4,0.4") == "0.4,0.4" and m.dec_point("Rear") == "Rear")
    check("regional: GUI values with a decimal comma compare and parse", m.Slicer.same("0,2", "0.20")
          and m.Slicer._num("0,2") == 0.2 and m.Slicer._num("0.4,0.4") == 0.4 and m._num_parts("15,5%") == (15.5, "%")
          and not m.Slicer.same("0.4,0.4", "0.4"))
    check("regional: profile values accept a decimal comma", m.to_ini_value("fill_density", "15,5%", "15%")[0] == "15.5%"
          and m.to_ini_value("layer_height", "0,15", "0.2")[0] == "0.15"
          and m.to_ini_value("retract_length[0]", "0,8", "0.7,0.7")[0] == "0.8,0.7")
    d = tempfile.mkdtemp()
    g = os.path.join(d, "c.gcode")
    open(g, "w").write("; filament used [g] = 10\n; estimated printing time (normal mode) = 1h\n"
                       "; prusaslicer_config = begin\n; filament_type = PLA\n; filament_cost = 20\n; prusaslicer_config = end\n")
    r = m.print_cost(g, power_w="100", price_kwh="0,5")
    check("regional: print_cost with '0,5' as price", r["price_kwh"] == 0.5 and r["electricity_cost"] == 0.05, r)
    check("regional: height range bounds with a decimal comma", m.plan_layer_ranges(
        {"layer_height": "0.2", "min_layer_height": "0.07", "max_layer_height": "0.3"}, 10.0,
        [{"min_z": "2,5", "max_z": "4", "settings": {"layer_height": "0,1"}}])[0][0][:2] == (2.5, 4.0))


def offline_plate():
    """Plate builder (#33): ASCII = binary STL, bed shape, shelf packing (inside the bed, no overlap
    incl. spacing, centred, refusals), project 3MF round trip (objects, copies as build items at
    the packed positions, complete config embedded)."""
    import os, struct, tempfile
    d = tempfile.mkdtemp()
    a = os.path.join(d, "A.stl")
    cube_stl(a, 20)
    ta = m.read_stl(a)
    b = os.path.join(d, "B.stl")
    with open(b, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(ta)))
        for t in ta:
            f.write(struct.pack("<12f", 0, 0, 0, *[c / 2 for p in t for c in p]) + b"\0\0")
    tb = m.read_stl(b)
    check("plate: ASCII and binary STL read", len(ta) == 12 and len(tb) == 12
          and max(c for t in tb for p in t for c in p) == 10.0, (len(ta), len(tb)))
    check("plate: bed shape parsed", m.bed_rect({"bed_shape": "0x-4,250x-4,250x216,0x216"}) == (0, -4, 250, 216)
          and m.bed_rect({}) == (0, 0, 250, 220))
    bed = (0.0, 0.0, 250.0, 220.0)
    sizes = [(20, 20)] * 5 + [(10, 10)] * 3 + [(120, 40)]
    pos = m.arrange_shelf(sizes, bed, 6)
    boxes = [(x, y, x + w, y + dd) for (x, y), (w, dd) in zip(pos, sizes)]
    inside = all(bx0 >= 0 and by0 >= 0 and bx1 <= 250 and by1 <= 220 for bx0, by0, bx1, by1 in boxes)
    apart = all(b1[2] + 6 - 1e-6 <= b2[0] or b2[2] + 6 - 1e-6 <= b1[0] or b1[3] + 6 - 1e-6 <= b2[1]
                or b2[3] + 6 - 1e-6 <= b1[1] for i, b1 in enumerate(boxes) for b2 in boxes[i + 1:])
    cx = (min(bx[0] for bx in boxes) + max(bx[2] for bx in boxes)) / 2
    cy = (min(bx[1] for bx in boxes) + max(bx[3] for bx in boxes)) / 2
    check("plate: packed inside the bed, 6 mm apart, centred", inside and apart and abs(cx - 125) < 1e-6
          and abs(cy - 110) < 1e-6, boxes)
    for bad, why in (([(260, 10)], "larger than the bed"), ([(100, 100)] * 9, "do not fit")):
        try:
            m.arrange_shelf(bad, bed, 6)
            check(f"plate: refused ({why})", False)
        except ValueError as e:
            check(f"plate: refused ({why})", why in str(e), e)
    base = os.path.join(d, "base.ini")
    open(base, "w").write("bed_shape = 0x0,250x0,250x220,0x220\nfill_density = 15%\nbinary_gcode = 1\n"
                          "post_process = C:\\evil.exe\nperimeters = 2\n")
    r = m.plate_build([{"file": a, "copies": 2}, b], config=base, overrides={"fill_density": "21%"}, out_dir=d)
    items = m.read_3mf(r["file"])
    mins = sorted((round(min(p[0] for t in it["triangles"] for p in t), 2), round(min(p[1] for t in it["triangles"] for p in t), 2))
                  for it in items)
    cfg, kind = m.read_config_file(r["file"])
    check("plate: 3MF with 2 objects, 3 build items at distinct positions", r["ok"] and r["instances"] == 3
          and len(items) == 3 and len(set(mins)) == 3 and [o["copies"] for o in r["objects"]] == [2, 1], (r, mins))
    check("plate: complete config embedded (change + forced values)", kind == "project" and cfg.get("fill_density") == "21%"
          and cfg.get("binary_gcode") == "0" and cfg.get("post_process", "x") == "" and cfg.get("perimeters") == "2", cfg)
    check("plate: names from the files", sorted(i["name"] for i in r["objects"]) == ["A", "B"], r["objects"])


def offline_object_rows():
    """Object list parsing (1.31.2, found on a real project 2026-11-28): arrow / icon glyphs do not
    count as indent, 'Layers' and layer ranges get their own levels and kinds (settings after a
    range belong to it), and a selected row is readable in both looks (black on light blue with
    focus, white on grey without)."""
    sc = 2.25  # 216 DPI, as on the user's monitor
    # 1.33.1: real values of 2026-11-29 (two selected objects, OCR text_angle -2.3 deg on the fixed image,
    # 911 x 1666 list): the deskewed rectangles land on the raw ones again (raw x 35, centre y 30 / 81).
    a = m.unskew_rect((67, 1, 177, 29), -2.3, 911, 1666)
    b = m.unskew_rect((65, 52, 177, 29), -2.3, 911, 1666)
    check("object rows: skewed OCR rectangles rotated back", abs(a[0] - 35) < 2 and abs(b[0] - 35) < 2
          and abs(a[1] + 14.5 - 30) < 2 and abs(b[1] + 14.5 - 81) < 2, (a, b))
    check("object rows: no text angle = rectangle unchanged", m.unskew_rect((5, 6, 7, 8), 0.0, 100, 100) == (5, 6, 7, 8))
    rows2 = m.classify_object_rows([("zig_zag_tree.stl", 123, 30, a[0]), ("zig_zag_tree.stl", 123, 81, b[0])], sc, set())
    check("object rows: two selected objects stay objects", [r["level"] for r in rows2] == [0, 0]
          and [r["object"] for r in rows2] == [0, 1], rows2)
    rows = [("v Shape-Box", 100, 30, 14 * sc), ("Infill", 100, 81, 38 * sc), ("v Shape-Cylinder", 100, 132, 14 * sc),
            ("v Layers", 100, 183, 36 * sc), ("\ufffd Range 0.00-2.00 (mm) 0", 100, 229, 38 * sc),
            ("Speed", 100, 270, 38 * sc), ("v Shape-Cone", 100, 320, 14 * sc), ("Modifier-Box", 100, 360, 38 * sc),
            ("lnfill", 100, 400, 38 * sc)]
    out = m.classify_object_rows(rows, sc, {"infill", "speed"})
    got = [(r["text"], r["level"], r["kind"], r["object"], r.get("range")) for r in out]
    check("object rows: levels and kinds incl. layer ranges", got == [
        ("Shape-Box", 0, "object", 0, None), ("Infill", 1, "settings", 0, None), ("Shape-Cylinder", 0, "object", 1, None),
        ("Layers", 1, "layers", 1, None), ("Range 0.00-2.00 mm", 2, "layer range", 1, None),
        ("Speed", 3, "settings", 1, "Range 0.00-2.00 mm"), ("Shape-Cone", 0, "object", 2, None),
        ("Modifier-Box", 1, "part / modifier / painting", 2, None), ("Infill", 1, "settings", 2, None)], got)
    check("object rows: text indent skips arrow and icon glyphs",
          (m.row_text_left([(8, "v"), (32, "Shape-Box")]), m.row_text_left([(53, "\ufffd"), (86, "Range")]),
           m.row_text_left([(10, "v")])) == (32, 86, 10))
    w = 16
    raw = bytearray()
    for x in range(w):  # band 1, focused selection: black text on light blue (BGRA)
        raw += bytes((0, 0, 0, 255)) if x in (3, 4) else bytes((255, 232, 204, 255))
    raw += bytes((255, 255, 255, 255)) * w  # a white list row between the bands
    for x in range(w):  # band 2, unfocused selection: white text on grey
        raw += bytes((255, 255, 255, 255)) if x == 5 else (bytes((235, 235, 235, 255)) if x == 6 else bytes((215, 215, 215, 255)))
    o = m._fix_selection(bytes(raw), w, 3)
    g0, g2 = [o[i * 4 + 1] for i in range(w)], [o[2 * w * 4 + i * 4 + 1] for i in range(w)]
    check("object rows: selected row readable in both looks (dark text, anti-aliasing kept)",
          g0 == [255, 255, 255, 0, 0] + [255] * 11 and g2[5] == 0 and 100 < g2[6] < 200
          and all(v == 255 for i, v in enumerate(g2) if i not in (5, 6)), (g0, g2))


def offline_printables():
    """Printables (#24) against a simulated GraphQL API + file host on localhost: search mapping
    and filters, details, download plan without confirm, real download with confirm, no overwrite,
    paid model refused, foreign file host refused, API error and dead network as clean errors."""
    import http.server, os, tempfile, threading
    hits = {"files": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):  # file host
            hits["files"] += 1
            body = b"solid x\nendsolid x\n" * 50
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            q = m.json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            text, var = q["query"], q.get("variables") or {}
            port = self.server.server_address[1]
            if "searchPrints2" in text:
                items = [{"id": "1", "name": "Free part", "slug": "free-part", "likesCount": 5, "downloadCount": 9, "makesCount": 1,
                          "ratingAvg": "4.567", "ratingCount": 3, "datePublished": "2026-01-02T03:04:05", "price": None,
                          "premium": False, "nsfw": False, "license": {"name": "Creative Commons \u2014 Attribution  \u2014 Share Alike"}, "category": {"name": "Tools"},
                          "tags": [{"name": "a"}], "image": {"filePath": "media/x.png"}, "user": {"publicUsername": "Bob"}},
                         {"id": "2", "name": "Store part", "slug": "store", "price": "3.50", "premium": False, "nsfw": False},
                         {"id": "3", "name": "Hidden", "slug": "h", "price": None, "premium": False, "nsfw": True}]
                out = {"data": {"searchPrints2": {"totalCount": 3, "items": items}}}
            elif "print(id:" in text:
                pid = var["id"]
                if pid == "404":
                    out = {"data": {"print": None}}
                else:
                    out = {"data": {"print": {"id": pid, "name": "Part " + pid, "slug": "part", "summary": "s",
                           "description": "<p>Hello &amp; <b>world</b></p><p>Line 2</p>", "price": 5 if pid == "7" else None,
                           "premium": False, "license": {"name": "CC BY", "abbreviation": "BY"}, "user": {"publicUsername": "Bob"},
                           "printDuration": 61, "numPieces": 2, "materials": [{"name": "PLA"}], "category": {"path": [{"name": "Tools"},
                           {"name": "Hand"}]}, "stls": [{"id": "11", "name": "a.stl", "fileSize": "2000"}, {"id": "12", "name": "b.stl",
                           "fileSize": 3000}], "gcodes": [{"id": "13", "name": "a.gcode", "fileSize": 9000}], "slas": [], "otherFiles": []}}}
            elif "getDownloadLink" in text:
                host = "evil.example" if '"12"' in text and os.environ.get("MCP_TEST_EVIL") else f"127.0.0.1:{port}"
                out = {"data": {"getDownloadLink": {"ok": True, "output": {"link": f"http://{host}/f.stl"}, "errors": None}}}
                hits["links"] = hits.get("links", 0) + 1
                if os.environ.get("MCP_TEST_BLOCK"):  # bot protection, as seen on 2026-12-24
                    out = {"data": {"getDownloadLink": {"ok": False, "output": None,
                                                        "errors": [{"messages": ["turnstile_verification_failed"]}]}}}
            elif "broken" in text:
                out = {"errors": [{"message": "Cannot query field 'x'"}]}
            else:
                out = {"data": {}}
            body = m.json.dumps(out).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    old_api, old_hosts = m.PRINTABLES_API, m.PRINTABLES_FILE_HOSTS
    m.PRINTABLES_API = f"http://127.0.0.1:{srv.server_address[1]}/graphql/"
    m.PRINTABLES_FILE_HOSTS = ("127.0.0.1",)
    d = tempfile.mkdtemp()
    try:
        r = m.printables_search("part")
        check("printables: search mapped, NSFW hidden", r["ok"] and [x["name"] for x in r["models"]] == ["Free part", "Store part"]
              and r["models"][0]["url"].endswith("/model/1-free-part") and r["models"][0]["rating"] == 4.57
              and r["models"][0]["image"].startswith(m.PRINTABLES_MEDIA) and r["models"][1]["paid"]
              and r["models"][0]["license"] == "Creative Commons, Attribution, Share Alike", r)
        check("printables: free_only drops paid", [x["name"] for x in m.printables_search("part", free_only=True)["models"]] == ["Free part"])
        for bad, kw in (("ordering", {"ordering": "nonsense"}), ("empty words", {})):
            try:
                m.printables_search("" if bad == "empty words" else "x", **kw)
                check(f"printables: {bad} refused", False)
            except ValueError:
                check(f"printables: {bad} refused", True)
        r = m.printables_model("https://www.printables.com/model/5-part")
        check("printables: details (link parsed, text, files, print data)", r["id"] == "5" and r["description"] == "Hello & world\nLine 2"
              and [f["type"] for f in r["files"]] == ["stl", "stl", "gcode"] and r["print"]["pieces"] == 2
              and r["category"] == "Tools > Hand", r)
        try:
            m.printables_model("404")
            check("printables: unknown model = clean error", False)
        except ValueError as e:
            check("printables: unknown model = clean error", "not found" in str(e))
        r = m.printables_download("5", out_dir=d)
        check("printables: without confirm only the plan", r.get("needs_confirmation") and len(r["files"]) == 2
              and not os.listdir(d) and hits["files"] == 0, r)
        r = m.printables_download("5", confirm=True, out_dir=d)
        check("printables: download with confirm (STL files only by default)", r["ok"] and sorted(os.listdir(d)) == ["a.stl", "b.stl"]
              and hits["files"] == 2, r)
        r = m.printables_download("5", files=["a.stl"], confirm=True, out_dir=d)
        check("printables: existing file never overwritten", r["ok"] and "skipped" in r["downloaded"][0] and hits["files"] == 2, r)
        r = m.printables_download("7", confirm=True, out_dir=d)
        check("printables: paid model refused", not r["ok"] and "paid" in r["error"], r)
        os.environ["MCP_TEST_EVIL"] = "1"
        d2 = tempfile.mkdtemp()
        r = m.printables_download("5", files=["b.stl"], confirm=True, out_dir=d2)
        check("printables: link to a foreign host refused", not r["ok"] and "no usable download link" in r["downloaded"][0]["error"]
              and not os.listdir(d2), r)
        os.environ.pop("MCP_TEST_EVIL", None)
        os.environ["MCP_TEST_BLOCK"] = "1"
        d3, n0 = tempfile.mkdtemp(), hits["links"]
        r = m.printables_download("5", confirm=True, out_dir=d3)
        check("printables: browser check reported, model link given, asked once, nothing written", not r["ok"] and r.get("blocked")
              and r["url"] in r["note"] and len(r["downloaded"]) == 2 and hits["links"] == n0 + 1 and not os.listdir(d3), r)
        os.environ.pop("MCP_TEST_BLOCK", None)
        try:
            m.printables_query("query { broken }")
            check("printables: API error = clean error", False)
        except RuntimeError as e:
            check("printables: API error = clean error", "Printables API" in str(e) and "may have changed" in str(e))
        m.PRINTABLES_API = "http://127.0.0.1:1/graphql/"
        try:
            m.printables_search("x")
            check("printables: no network = clean error", False)
        except RuntimeError as e:
            check("printables: no network = clean error", "not reachable" in str(e), e)
    finally:
        m.PRINTABLES_API, m.PRINTABLES_FILE_HOSTS = old_api, old_hosts
        os.environ.pop("MCP_TEST_EVIL", None)
        os.environ.pop("MCP_TEST_BLOCK", None)
        srv.shutdown()


def offline_manual():
    """Manual completeness: size and a GUI location (or the reason for none) for every entry."""
    st = m.manual()["settings"]
    check("manual size >= 589", len(st) >= 589, len(st))
    check("every entry gui or gui_access", all(("gui" in e) or ("gui_access" in e) for e in st.values()))


def offline_show():
    """Learning mode (#46): box around label + field + unit, scrolling page, hidden settings. No window needed."""
    from types import SimpleNamespace as NS
    # main > page > group box > row panel > two fields, each with an edit inside (sizes from a real page).
    R = {"main": (0, 0, 2560, 1390), "page": (250, 141, 2560, 1380), "group": (260, 402, 2550, 569), "panel": (271, 430, 2539, 558),
         "w1": (664, 464, 760, 492), "e1": (667, 468, 731, 488), "w2": (969, 464, 1065, 492), "e2": (972, 468, 1036, 488),
         "box": (288, 464, 308, 492), "low": (664, 1500, 760, 1528)}
    P = {"page": "main", "group": "page", "panel": "group", "w1": "panel", "e1": "w1", "w2": "panel", "e2": "w2", "box": "panel", "low": "panel"}
    keep = {n: getattr(m, n) for n in ("user32", "rect", "cls", "children", "shown")}
    scrolled = []

    def send(h, msg, w, l):
        scrolled.append(w)
        for k in ("low",):
            R[k] = tuple(v + (-60 if w in (1, 3) else 60) * (i % 2) for i, v in enumerate(R[k]))
    try:
        m.rect = lambda h: NS(**dict(zip(("left", "top", "right", "bottom"), R[h])))
        m.cls = lambda h: "Button" if h == "group" else "wx"
        m.children = lambda p: [c for c, q in P.items() if q == p]
        m.shown = lambda h: True
        m.user32 = NS(GetParent=P.get, GetDpiForWindow=lambda h: 96, GetWindowLongW=lambda h, i: 0x200000, SendMessageW=send)
        check("frame: page = parent of the group box", m.settings_page("e1", "main") == "page")
        b1, b2 = m.frame_box("e1", "main", "°C"), m.frame_box("e2", "main", "°C")
        check("frame: label and unit inside, starts at the row", b1 == (266, 459, 791, 497), b1)
        check("frame: second field of a row does not touch the first", b2[0] > 760 and b2[2] == 1096, b2)
        check("frame: no unit = ends at the field", m.frame_box("e1", "main")[2] == 765)
        check("frame: visible field is not scrolled", m.into_view("e1", "main") and not scrolled)
        check("frame: field below the page is scrolled in", m.into_view("low", "main") and scrolled and R["low"][3] <= 1376, R["low"])
        m.user32.GetWindowLongW = lambda h, i: 0
        R["low"] = (664, 1500, 760, 1528)
        check("frame: page without scroll bar gives up", m.into_view("low", "main") is False)
    finally:
        for n, v in keep.items():
            setattr(m, n, v)
    s = m.Slicer.__new__(m.Slicer)
    s.current_mode = lambda: "beginner"
    s.set_mode = s.locate = lambda *a: (_ for _ in ()).throw(AssertionError("must not touch the GUI"))
    r = s.show("filament_shrinkage_compensation_z")
    check("show: hidden setting is reported, mode not switched", r["ok"] is False and r["needs_mode"] == "normal" and "switch_mode" in r["next"], r)


def offline_postprocess():
    """Pause / filament change / temperature inserted at the right layers; original untouched."""
    import tempfile, os
    d = tempfile.mkdtemp()
    g = os.path.join(d, "part.gcode")
    body = ["; generated by PrusaSlicer"]
    for n in range(1, 41):
        z = round(0.2 * n, 2)
        body += [";LAYER_CHANGE", f";Z:{z}", ";HEIGHT:0.2", f"G1 Z{z}", f"G1 X1 E1 ; layer {n}"]
    text = "\n".join(body) + "\n"
    open(g, "w").write(text)
    r = m.gcode_postprocess(g, [{"type": "pause", "z": 4.0}, {"type": "color_change", "layer": 30},
                                {"type": "temperature", "layer": 2, "temp": 245}])
    out = open(r["output"]).read().splitlines()
    i = out.index("M601")
    check("pp pause before layer 21 (z 4.0)", "; layer 20" in out[i - 6] and r["inserted"][1]["layer"] == 21, out[i - 6:i + 3])
    check("pp color change + temperature", out.count("M600") == 1 and "M104 S245" in out)
    check("pp original unchanged", open(g).read() == text)
    for bad in ([{"type": "pause"}], [{"type": "pause", "layer": 99}], [{"type": "x", "layer": 1}]):
        try:
            m.gcode_postprocess(g, bad)
            check(f"pp refuses {bad}", False)
        except ValueError:
            check(f"pp refuses {bad}", True)


def offline_prusalink():
    """Upload / control against a fake PrusaLink on 127.0.0.1 (API key auth)."""
    import os, tempfile, threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    log = []
    stored = {}  # file name -> time: what the fake printer has on its USB storage
    sim = {"state": "IDLE", "material": "PLA", "nozzle": 0.4}  # switchable for the preflight tests (#35)

    class H(BaseHTTPRequestHandler):
        """Fake PrusaLink HTTP handler (API key 'test'): status, job, storage, file upload / start / delete, job control."""
        def log_message(self, *a):
            """Silence the default request log."""
            pass

        def _do(self):
            """Handle any method: check the key, answer like PrusaLink, log method / path / start flag."""
            n = int(self.headers.get("Content-Length") or 0)
            self.rfile.read(n) if n else b""
            log.append((self.command, self.path, self.headers.get("Print-After-Upload")))
            code, obj = 404, {}
            if self.headers.get("X-Api-Key") != "test":
                code = 401
            elif self.path == "/api/v1/status":
                code, obj = 200, {"printer": {"state": sim["state"]}, "job": {"id": 7, "progress": 5}}
            elif self.path == "/api/printer":  # legacy endpoint: the filament set on the printer
                code, obj = 200, {"telemetry": {"material": sim["material"]}}
            elif self.path == "/api/v1/info":
                code, obj = 200, {"nozzle_diameter": sim["nozzle"]}
            elif self.path == "/api/v1/job":
                code, obj = 200, {"file": {"display_name": "a.gcode"}}
            elif self.path == "/api/v1/storage":
                code, obj = 200, {"storage_list": [{"path": "/usb", "available": True, "read_only": False}]}
            elif self.path == "/api/v1/files/usb" and self.command == "GET":
                code, obj = 200, {"children": [{"display_name": k, "name": k[:8].upper(), "type": "PRINT_FILE",
                                                "m_timestamp": v} for k, v in stored.items()]}
            elif self.path.startswith("/api/v1/files/usb/") or self.path.startswith("/api/v1/job/7"):
                code = 201 if self.command == "PUT" and "files" in self.path else 204
                if code == 201:
                    stored[m.re.sub(r".*/", "", self.path)] = int(time.time())
            body = m.json.dumps(obj).encode() if code == 200 else b""
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        do_GET = do_PUT = do_POST = do_DELETE = _do
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = tempfile.mkdtemp()
    cfg = os.path.join(d, "prusalink.json")
    # Switch on, codes off: the pre-1.20 behaviour (confirm=true alone); codes: see offline_control.
    open(cfg, "w").write(m.json.dumps({"host": f"127.0.0.1:{srv.server_address[1]}", "api_key": "test",
                                       "printer_control": True, "control_code": False}))
    old = m.PRUSALINK_FILE
    m.PRUSALINK_FILE = m.Path(cfg)
    try:
        g = os.path.join(d, "a.gcode")
        open(g, "w").write(";LAYER_CHANGE\n")
        n0 = len(log)
        r = m.link_upload(g, start=True)
        check("link upload needs confirmation", r.get("needs_confirmation") and not any(x[0] == "PUT" for x in log[n0:]))
        r = m.link_upload(g, start=True, confirm=True)
        put = [x for x in log if x[0] == "PUT"][-1]
        check("link upload + start", r["ok"] and put[2] == "?1", (r, put))
        sim["state"] = "PRINTING"
        check("link stop needs confirmation", m.link_control("stop").get("needs_confirmation"))
        check("link pause", m.link_control("pause", confirm=True)["ok"])
        check("link status", m.link_status()["state"] == "PRINTING")
        offline_preflight(d, sim, log)
        sim["state"] = "IDLE"
        offline_control(cfg, srv, log, g)
        offline_uploads(d, stored, cfg, srv)
        offline_latest(d, cfg)
    finally:
        m.PRUSALINK_FILE = old
        srv.shutdown()


def offline_preflight(d, sim, log):
    """Preflight (#35) against the simulated printer: each check passes / blocks as expected, a
    blocker stops upload with start before any request or code, override lets it through to the
    gate, upload without start is not checked, the risk report runs when it is missing."""
    import os
    g = os.path.join(d, "pf.gcode")
    make_gcode(g)  # synthetic export: ASA, nozzle 0.4, with a high bridge finding
    puts = lambda: sum(1 for x in log if x[0] == "PUT")
    m.RISK_SEEN.clear()
    sim.update(state="PRINTING", material="PLA", nozzle=0.6)
    pf = m.preflight(g)
    st = {c["check"]: c["status"] for c in pf["checks"]}
    check("preflight: busy printer, wrong filament, wrong nozzle, high risk = blockers",
          not pf["ok"] and st == {"printer idle": "block", "filament": "block", "nozzle": "block", "risk report": "block"}, pf)
    check("preflight: missing risk report is run on the spot", m.risk_check_of(g).get("checked"))
    p0 = puts()
    m.RISK_SEEN.clear()  # 1.39.2 (T7 finding): the answer must show the report the preflight just ran
    r = m.link_upload(g, start=True, confirm=True)
    check("preflight: answer shows the risk report the preflight just ran", (r.get("risk_check") or {}).get("checked"),
          r.get("risk_check"))
    check("preflight: upload with start blocked before any request", r.get("preflight_blocked") and puts() == p0
          and "printer idle" in r["error"], r)
    r = m.link_upload(g, start=True, confirm=True, override_preflight=True)
    check("preflight: override reaches the gate and uploads", r.get("ok") and puts() == p0 + 1
          and r["preflight"].get("overridden"), r)
    r = m.link_upload(g, start=False, confirm=True)
    check("preflight: upload without start is not checked", r.get("ok") and "preflight" not in r, r)
    sim.update(state="IDLE", material="asa", nozzle=0.4)
    st = {c["check"]: c["status"] for c in m.preflight(g)["checks"]}
    check("preflight: matching printer passes (material case-insensitive), only the risk blocks",
          st == {"printer idle": "pass", "filament": "pass", "nozzle": "pass", "risk report": "block"}, st)
    sim.update(material="---")
    st = {c["check"]: c["status"] for c in m.preflight(g)["checks"]}
    check("preflight: no filament set on the printer = warning", st["filament"] == "warn", st)
    clean = os.path.join(d, "pf_clean.gcode")
    make_gcode(clean, material="PLA", bridge=5.0, fast_travel=False, tiny_top=False, maxflow=40, slowdown=0)
    sim.update(material="PLA")
    pf = m.preflight(clean)
    st = {c["check"]: c["status"] for c in pf["checks"]}
    check("preflight: clean file on a matching printer = ok", pf["ok"] and st.get("risk report") in ("pass", "warn")
          and st["nozzle"] == "pass" and st["filament"] == "pass", pf)
    sim.update(state="PRINTING", material="PLA", nozzle=0.4)


def offline_latest(d, cfg):
    """latest_gcode: a newer file in a recursive "gcode_folders" entry wins over the ini folder."""
    import os
    sub = os.path.join(d, "exports", "Christmas")
    os.makedirs(sub)
    newest = os.path.join(sub, "reindeer.gcode")
    open(newest, "w").write(";LAYER_CHANGE\n")
    c = m.json.loads(open(cfg).read())
    c["gcode_folders"] = [os.path.join(d, "exports")]
    open(cfg, "w").write(m.json.dumps(c))
    check("latest_gcode searches gcode_folders recursively", m.latest_gcode() == m.Path(newest), m.latest_gcode())


def offline_uploads(d, stored, cfg, srv):
    """Size-based timeout; a 1.5 MB file uploads in the background and ends 'done'; a request that
    fails after the data arrived counts as done (file list), one whose file is missing as failed."""
    import os
    # Own config (switch on, codes off): offline_control leaves the codes switched on.
    open(cfg, "w").write(m.json.dumps({"host": f"127.0.0.1:{srv.server_address[1]}", "api_key": "test",
                                       "printer_control": True, "control_code": False}))
    T = m.upload_timeout_s
    check("upload timeout grows with size", T(10 * 1024) == 61 and T(5145 * 1024) == 746
          and T(100 * 1024 * 1024) == 1200, (T(10 * 1024), T(5145 * 1024), T(100 * 1024 * 1024)))
    big = os.path.join(d, "big.gcode")
    open(big, "w").write(";LAYER_CHANGE\n" + "G1 X1 Y1 E0.1\n" * 110000)  # ~1.5 MB
    r = m.link_upload(big, start=False, confirm=True)
    check("big upload returns at once in the background", r.get("uploading") and r.get("background")
          and r["timeout_s"] >= 60, r)
    for _ in range(50):
        if m.UPLOADS["big.gcode"]["state"] != "uploading":
            break
        time.sleep(0.1)
    st = m.upload_status("big")["uploads"][0]
    check("background upload ends done", st["state"] == "done" and st["http_status"] == 201
          and "big.gcode" in stored, st)
    real = m.prusalink_request

    def failing(method, path, **kw):
        """PUT stores the file, then the connection 'times out' (like the reindeer upload)."""
        if method == "PUT":
            stored[m.re.sub(r".*/", "", path)] = int(time.time())
            raise TimeoutError("timed out")
        return real(method, path, **kw)
    small = os.path.join(d, "late.gcode")
    open(small, "w").write(";LAYER_CHANGE\n")
    m.prusalink_request = failing
    try:
        r = m.link_upload(small, confirm=True)
        check("timeout after the data arrived = done (file list checked)", r["ok"] and r["state"] == "done"
              and "on the printer" in r.get("note", ""), r)
        m.prusalink_request = lambda method, path, **kw: (_ for _ in ()).throw(TimeoutError("timed out")) \
            if method == "PUT" else real(method, path, **kw)
        gone = os.path.join(d, "gone.gcode")
        open(gone, "w").write(";LAYER_CHANGE\n")
        r = m.link_upload(gone, confirm=True)
        check("timeout and file missing = failed", not r["ok"] and r["state"] == "failed"
              and "timed out" in r.get("error", ""), r)
    finally:
        m.prusalink_request = real


def offline_control(cfg, srv, log, g):
    """Control gate against the simulated printer: switch, one-time codes (captured from the
    notification, which is replaced here), single use, binding, expiry, tries, CLI trusted."""
    shown = []
    real_show, real_reg = m.show_notification, m.reg_dword
    m.show_notification = lambda title, text: shown.append(text) or True
    m.reg_dword = lambda subkey, name: None  # deterministic: every switch at its default (on)
    host = f"127.0.0.1:{srv.server_address[1]}"
    try:
        def code():
            """The 6-digit code of the last notification."""
            return m.re.search(r"Code (\d{6})", shown[-1]).group(1)

        def puts():
            """Number of state-changing requests the fake printer received."""
            return sum(1 for x in log if x[0] in ("PUT", "POST", "DELETE"))
        open(cfg, "w").write(m.json.dumps({"host": host, "api_key": "test"}))
        n0, k0 = len(log), puts()
        r = m.link_control("pause", confirm=True)
        check("control: switch missing = refused, no request", r.get("disabled") and len(log) == n0, r)
        open(cfg, "w").write(m.json.dumps({"host": host, "api_key": "test", "printer_control": True}))
        r = m.link_control("pause")
        c = code()
        check("control: code shown, never in the result", r.get("needs_confirmation") and c not in m.json.dumps(r), r)
        r = m.link_control("pause", confirm=True, code="000000" if c != "000000" else "111111")
        check("control: wrong code refused", r.get("needs_code") and puts() == k0, r)
        r = m.link_control("stop", confirm=True, code=c)
        check("control: code of another action refused", r.get("needs_code") and puts() == k0, r)
        r = m.link_control("pause", confirm=True, code=c)
        check("control: right code runs", r.get("ok") and puts() == k0 + 1, r)
        r = m.link_control("pause", confirm=True, code=c)
        check("control: code is single use", r.get("needs_code") and puts() == k0 + 1, r)
        m.link_control("resume")
        c = code()
        for fp in m._PENDING_CODES:
            m._PENDING_CODES[fp]["expires"] = 0
        r = m.link_control("resume", confirm=True, code=c)
        check("control: expired code refused", r.get("needs_code") and puts() == k0 + 1, r)
        m.link_control("resume")
        c = code()
        for _ in range(m.CODE_MAX_TRIES):
            m.link_control("resume", confirm=True, code="x")
        r = m.link_control("resume", confirm=True, code=c)
        check("control: code void after too many tries", r.get("needs_code") and puts() == k0 + 1, r)
        m.link_upload(g, start=True)
        c = code()
        time.sleep(0.05)
        open(g, "a").write("; changed\n")
        r = m.link_upload(g, start=True, confirm=True, code=c)
        check("control: upload code void after the file changed", r.get("needs_code") and puts() == k0 + 1, r)
        r = m.link_control("pause", confirm=True, trusted=True)
        check("control: CLI (trusted) needs no code", r.get("ok") and puts() == k0 + 2, r)
        offline_notify_switches(shown)
        check("control: no request while notifications were off", puts() == k0 + 2)
    finally:
        m.show_notification, m.reg_dword = real_show, real_reg
        m._PENDING_CODES.clear()


def offline_notify_switches(shown):
    """T1 bug (2026-11-28): toasts off, but a code was issued anyway. Each known switch (mocked
    registry value) now stops the gate before a code exists; a failing PowerShell withdraws it."""
    m._PENDING_CODES.clear()
    for subkey, name, off, _ in m.NOTIFY_SWITCHES:
        m.reg_dword = lambda sk, nm, s=subkey, n=name, v=off: v if (sk, nm) == (s, n) else None
        n0 = len(shown)
        r = m.link_control("pause")
        check(f"notify: {name} off = no code issued", r.get("notifications_off") and not r.get("needs_confirmation")
              and not m._PENDING_CODES and len(shown) == n0 and "no one-time code" in r.get("error", ""), r)
    m.reg_dword = lambda subkey, name: 1 if name == "ToastEnabled" else None  # explicit "on" values
    check("notify: ToastEnabled = 1 counts as on", m.notifications_state() == (True, None))
    m.reg_dword = lambda subkey, name: None
    real_show = m.show_notification
    m.show_notification = lambda title, text: False
    try:
        r = m.link_control("pause")
        check("notify: PowerShell failure = code withdrawn", r.get("notifications_off") and not m._PENDING_CODES, r)
    finally:
        m.show_notification = real_show
    r = m.link_control("pause")
    check("notify: all switches on = code issued", r.get("needs_confirmation") and len(m._PENDING_CODES) == 1, r)
    m._PENDING_CODES.clear()


def offline_wait():
    """printer_wait: a fake printer goes PRINTING -> FINISHED after 3 polls."""
    import os, tempfile, threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    calls = {"n": 0}

    class H(BaseHTTPRequestHandler):
        """Fake PrusaLink status endpoint: PRINTING for the first polls, then FINISHED."""
        def log_message(self, *a):
            """Silence the default request log."""
            pass

        def do_GET(self):
            """Answer status polls (state changes after 3 polls) and the job request."""
            if self.path == "/api/v1/status":
                calls["n"] += 1
                state = "PRINTING" if calls["n"] < 4 else "FINISHED"
                obj = {"printer": {"state": state}, "job": {"id": 1, "progress": min(100, calls["n"] * 30)}}
            else:
                obj = {"file": {"display_name": "a.gcode"}}
            body = m.json.dumps(obj).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = tempfile.mkdtemp()
    cfg = os.path.join(d, "prusalink.json")
    open(cfg, "w").write(m.json.dumps({"host": f"127.0.0.1:{srv.server_address[1]}", "api_key": "x"}))
    old = m.PRUSALINK_FILE
    m.PRUSALINK_FILE = m.Path(cfg)
    try:
        r = m.link_wait("finished", timeout_s=20, interval_s=0.2)
        check("wait until finished", r["reason"].startswith("job ended: FINISHED") and
              [x["state"] for x in r["states"]] == ["PRINTING", "FINISHED"], r)
        calls["n"] = -1000  # printer keeps PRINTING for the whole window
        r = m.link_wait("change", timeout_s=0.5, interval_s=0.2)
        check("wait timeout reported", r["reason"].startswith("timeout"), r)
    finally:
        m.PRUSALINK_FILE = old
        srv.shutdown()


def offline_mesh():
    """Cube and T-shape: volume, bed contact, watertight, overhangs, best orientation."""
    def box(x0, y0, z0, x1, y1, z1):
        """Closed axis-aligned box as 12 outward-facing triangles."""
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        return [(v[a], v[b], v[c]) for a, b, c in f]
    c = m.mesh_stats(box(0, 0, 0, 20, 20, 20))
    check("mesh cube", abs(c["volume_mm3"] - 8000) < 1 and c["watertight"] and c["bed_contact_mm2"] == 400 and c["overhang_mm2"] == 0, c)
    T = box(15, 0, 0, 25, 10, 20) + box(0, 0, 20, 40, 10, 25)
    t = m.mesh_stats(T)
    check("mesh T overhang", t["overhang_mm2"] == 400 and t["support_volume_est_mm3"] == 8000, t)
    best = m.suggest_orientation(T)[0]
    check("orientation T lies flat", best["support_volume_est_mm3"] == 0 and best["height_mm"] == 10, best)
    open_mesh = box(0, 0, 0, 10, 10, 10)[:-1]
    check("mesh open edges detected", m.mesh_stats(open_mesh)["open_or_nonmanifold_edges"] > 0)
    # 1.31.3 (T2): 'largest flat face down' must really point that face down, for any direction.
    import math, random
    rnd = random.Random(7)
    worst = 1.0
    for n in [(0, -0.7071, 0.7071), (0, 0, 1), (1, 0, 0), (-1, 0, 0)] + [tuple(rnd.uniform(-1, 1) for _ in range(3))
                                                                       for _ in range(100)]:
        L = math.sqrt(sum(x * x for x in n))
        nx, ny, nz = (x / L for x in n)
        t = (1, 0, 0) if abs(nx) < 0.9 else (0, 1, 0)
        u = (ny * t[2] - nz * t[1], nz * t[0] - nx * t[2], nx * t[1] - ny * t[0])
        lu = math.sqrt(sum(x * x for x in u))
        u = tuple(x / lu for x in u)
        v = (ny * u[2] - nz * u[1], nz * u[0] - nx * u[2], nx * u[1] - ny * u[0])
        R = m.orientation_candidates([((0, 0, 0), tuple(50 * x for x in u), tuple(50 * x for x in v))])[-1][1]
        worst = min(worst, -sum(R[2][k] * (nx, ny, nz)[k] for k in range(3)))
    check("orientation: largest face really goes down (any normal)", worst > 0.999, worst)
    a = math.radians(45)
    tilt = [tuple((p[0], p[1] * math.cos(a) - p[2] * math.sin(a), p[1] * math.sin(a) + p[2] * math.cos(a)) for p in tr)
            for tr in box(0, 0, 0, 30, 20, 10)]
    best = m.suggest_orientation(tilt)[0]
    check("orientation: 45 deg tilted box lies on its largest face", best["orientation"] == "largest flat face down"
          and abs(best["height_mm"] - 10) < 0.05 and abs(best["bed_contact_mm2"] - 600) < 1, best)


def offline_camera():
    """Camera: config rules, credential masking, PNG size, clean errors; ffmpeg on a synthetic
    lavfi test pattern (no camera, no network). ffmpeg parts SKIP when ffmpeg is not installed."""
    import os, tempfile
    d = tempfile.mkdtemp()
    cfg = os.path.join(d, "prusalink.json")
    old = m.PRUSALINK_FILE
    m.PRUSALINK_FILE = m.Path(cfg)
    try:
        open(cfg, "w").write(m.json.dumps({"host": "x", "camera_host": "10.0.0.9"}))
        check("camera url from camera_host", m.camera_url() == "rtsp://10.0.0.9/live")
        open(cfg, "w").write(m.json.dumps({"host": "x", "camera_rtsp": "rtsp://10.0.0.9:8554/cam", "camera_host": "y"}))
        check("camera_rtsp wins", m.camera_url() == "rtsp://10.0.0.9:8554/cam")
        for bad, exc in (({"host": "x"}, FileNotFoundError), ({"camera_rtsp": "file:///C:/Windows/win.ini"}, ValueError)):
            open(cfg, "w").write(m.json.dumps(bad))
            try:
                m.camera_url()
                check(f"camera url refuses {bad}", False)
            except exc:
                check(f"camera url refuses {bad}", True)
        check("mask url", m.mask_url("rtsp://u:secret@1.2.3.4/live") == "rtsp://***@1.2.3.4/live"
              and m.mask_url("rtsp://1.2.3.4/live") == "rtsp://1.2.3.4/live")
        check("png size", m.png_size(m.png_bytes(3, 2, b"\0" * 24)) == (3, 2) and m.png_size(b"xx") == (None, None))
        # Port 1 on localhost: nothing listens, so the TCP probe must fail fast with the RTSP hint.
        open(cfg, "w").write(m.json.dumps({"camera_rtsp": "rtsp://u:secret@127.0.0.1:1/live"}))
        t0 = time.time()
        try:
            m.camera_snapshot(save=False)
            check("camera refused port -> clean error", False)
        except RuntimeError as e:
            check("camera refused port -> clean error", "not reachable" in str(e) and "secret" not in str(e)
                  and time.time() - t0 < 5, e)
    finally:
        m.PRUSALINK_FILE = old
    if not m.find_ffmpeg():
        print("[SKIP] camera ffmpeg frame: ffmpeg not installed")
        return
    png = m.ffmpeg_frame(["-f", "lavfi", "-i", "testsrc=size=640x480:rate=1"], 320)
    check("ffmpeg frame scaled to 320 px", m.png_size(png) == (320, 240), m.png_size(png))
    png = m.ffmpeg_frame(["-f", "lavfi", "-i", "testsrc=size=640x480:rate=1"], 1920)
    check("ffmpeg frame never upscaled", m.png_size(png) == (640, 480), m.png_size(png))
    try:
        m.ffmpeg_frame(["-f", "lavfi", "-i", "no_such_filter"])
        check("ffmpeg error -> RuntimeError", False)
    except RuntimeError as e:
        check("ffmpeg error -> RuntimeError", "ffmpeg failed" in str(e), e)


def make_gcode(path, material="ASA", brim=0, slowdown=8, fast_flow=True, fast_travel=True,
               bridge=45.0, tiny_top=True, abs_e=False, maxflow=15, density=1.24, infill_below=False):
    """Synthetic PrusaSlicer-like G-code with known risks, each switchable: 120 mm ASA square
    without brim (warping), a 20 mm3/s infill line (limit 15), a 600 mm/s travel + M204 P5000
    (limits 500 / 4000), a 45 mm bridge, a 0.2 s top layer (cooling 8 s), end G-code at 600 mm/s."""
    import math
    area = math.pi * (1.75 / 2) ** 2
    L = []
    w = L.append
    w("; generated by PrusaSlicer 2.9.7 (synthetic test)")
    w("M83" if not abs_e else "M82")
    w("G90")
    w(";TYPE:Custom")
    w("G28")
    w("G1 X0 Y0 Z0.2 F9000")
    E = [0.0]
    def ext(x, y, mm3_per_mm, f):
        """Extrude to x, y with the given volume per mm of path."""
        ext.len = math.hypot(x - ext.x, y - ext.y)
        de = ext.len * mm3_per_mm / area
        E[0] += de
        w(f"G1 X{x:.3f} Y{y:.3f} E{(E[0] if abs_e else de):.5f} F{f}")
        ext.x, ext.y = x, y
    ext.x = ext.y = 0.0
    def travel(x, y, f=9000):
        """Travel move to x, y."""
        w(f"G1 X{x:.3f} Y{y:.3f} F{f}")
        ext.x, ext.y = x, y
    vpm = 0.45 * 0.2  # mm3 per mm of path
    def layer(n, z):
        w(";LAYER_CHANGE"); w(f";Z:{z}"); w(";HEIGHT:0.2"); w(f"G1 Z{z} F720")
    # layer 1: 120 x 120 mm square perimeter at 100 mm/s -> flow 9 mm3/s
    layer(1, 0.2)
    travel(10, 10)
    w(";TYPE:External perimeter"); w(";WIDTH:0.45")
    for x, y in ((130, 10), (130, 130), (10, 130), (10, 10)):
        ext(x, y, vpm, 6000)
    # layer 2: one fast infill line (flow = vpm * speed); 20 mm3/s needs 222 mm/s
    if bridge <= 10:
        w(";TYPE:Internal infill")
        travel(20, 50)
        ext(20 + bridge, 50, vpm, 6000)
    layer(2, 0.4)
    w(";TYPE:Internal infill"); w(";WIDTH:0.45")
    ext(130, 10, vpm, 13333 if fast_flow else 6000)
    if fast_travel:
        travel(10, 10, 36000)  # 600 mm/s on X, limit 500
    if fast_travel:
        w("M204 P5000 T4000")
    if infill_below:
        # Sparse infill under the bridge: lines across y = 50 every 9 mm (like 10 % grid), so the
        # bridge of layer 3 is an internal bridge with free spans of ~7 mm.
        w(";TYPE:Internal infill")
        for x in range(23, 66, 9):
            travel(x, 40)
            ext(x, 60, vpm, 6000)
    if bridge <= 10:  # clean files: something below the short bridge
        w(";TYPE:Internal infill")
        travel(20, 50)
        ext(20 + bridge, 50, vpm, 6000)
    # layer 3: a bridge line
    layer(3, 0.6)
    w(";TYPE:Bridge infill"); w(";WIDTH:0.45")
    travel(20, 50)
    ext(20 + bridge, 50, vpm, 1500)
    # layer 4: tiny 5 x 5 mm square at 100 mm/s = 0.2 s (or a big slow one)
    layer(4, 0.8)
    w(";TYPE:External perimeter")
    s = 5 if tiny_top else 100
    travel(10, 10)
    for x, y in ((10 + s, 10), (10 + s, 10 + s), (10, 10 + s), (10, 10)):
        ext(x, y, vpm, 6000 if tiny_top else 600)
    w(";TYPE:Custom"); w("G1 X0 Y200 F36000"); w("M84")
    cfg = {"filament_type": material, "filament_diameter": "1.75", "brim_width": brim,
           "filament_max_volumetric_speed": maxflow, "max_volumetric_speed": 0,
           "machine_max_feedrate_x": "500,200", "machine_max_feedrate_y": "500,200",
           "machine_max_feedrate_z": "12,12", "machine_max_feedrate_e": "100,100",
           "machine_max_acceleration_extruding": "4000,2500", "machine_max_acceleration_travel": "4000,2500",
           "machine_max_acceleration_retracting": "1200,1200", "slowdown_below_layer_time": slowdown,
           "chamber_temperature": 0, "chamber_minimal_temperature": 0, "printer_model": "COREONE",
           "filament_density": density, "nozzle_diameter": "0.4"}
    w("; prusaslicer_config = begin")
    for k, v in cfg.items():
        w(f"; {k} = {v}")
    w("; prusaslicer_config = end")
    open(path, "w").write("\n".join(L) + "\n")


def offline_bridges(d):
    """BridgeRule false positive (reindeer export, 2026-11-28): a long bridge line over sparse infill
    is an internal bridge and not rated; over air it is; on the first layer of the next object of a
    sequential print (Z goes down) it lies on the bed."""
    import os
    over = os.path.join(d, "bridge_over_infill.gcode")
    make_gcode(over, infill_below=True)
    r = m.gcode_risk_report(over)
    f = {x["rule"]: x for x in r["findings"]}
    check("bridge: 45 mm line over sparse infill = not rated", "bridges" not in f
          and r["bridges_supported_layers"] == 1, (f.get("bridges"), r.get("bridges_supported_layers")))
    br = m.BridgeRule(20, 40)
    mv = lambda line, layer, z, feat, x, y, dx: m.Move(line, layer, z, feat, "move", x, y, dx, 0, 0, 1.0, 1500,
                                                       abs(dx), 0.45, 0.2)
    # Object 1: layer 1 at Z 0.2, layer 2 at 0.4 (bridge over nothing printed below it).
    br.feed(mv(1, 1, 0.2, "External perimeter", 10, 0, 10))
    br.feed(mv(2, 2, 0.4, "Bridge infill", 130, 50, 30))
    # Object 2 (sequential): Z back to 0.2; its bridge on layer 3 lies on the bed.
    br.feed(mv(3, 3, 0.2, "Bridge infill", 130, 80, 30))
    res = br.result()
    check("bridge: over air rated, first layer of the next object = bed", res and res["count"] == 1
          and res["worst"]["layer"] == 2 and res["worst"]["free_span_mm"] == 30.0, res)
    br = m.BridgeRule(20, 40)
    br.feed(mv(1, 1, 0.2, "Internal infill", 30, 50, 30))     # 0..30 supported
    br.feed(mv(2, 2, 0.4, "Bridge infill", 70, 50, 70))       # 0..70: free from ~31 to 70
    res = br.result()
    span = res and res["worst"]["free_span_mm"]
    check("bridge: free span = unsupported part only", res and 37.5 <= span <= 39.5
          and res["severity"] == "medium", res)


def offline_risk():
    """Risk report on synthetic G-code: each rule fires with the right layer, the clean variant
    gives zero findings, absolute E (M82) equals relative E, arc lengths, .bgcode refused."""
    import math, os, tempfile
    d = tempfile.mkdtemp()
    risky, clean, absf = (os.path.join(d, n) for n in ("risky.gcode", "clean.gcode", "abs.gcode"))
    make_gcode(risky)
    r = m.gcode_risk_report(risky)
    f = {x["rule"]: x for x in r["findings"]}
    check("risk: all seven rules fire", set(f) == {"volumetric_flow", "machine_feedrate", "machine_acceleration",
                                                 "warping", "bridges", "layer_time", "mid_air"}, sorted(f))
    check("risk: flow 20 > 15 at layer 2", f["volumetric_flow"]["worst"]["layer"] == 2
          and f["volumetric_flow"]["worst"]["flow_mm3_s"] == 20.0 and f["volumetric_flow"]["severity"] == "high",
          f.get("volumetric_flow"))
    check("risk: feedrate X 600 > 500, end G-code not rated", f["machine_feedrate"]["count"] == 1
          and f["machine_feedrate"]["worst"]["axis"] == "x", f.get("machine_feedrate"))
    check("risk: M204 P5000 > 4000", f["machine_acceleration"]["worst"]["accel_mm_s2"] == 5000)
    check("risk: warping ASA 120 mm high", f["warping"]["severity"] == "high"
          and f["warping"]["worst"]["footprint_mm"] == "120 x 120 mm", f.get("warping"))
    check("risk: bridge 45 mm at layer 3", f["bridges"]["worst"]["layer"] == 3
          and f["bridges"]["worst"]["length_mm"] == 45.0 and f["bridges"]["worst"]["free_span_mm"] == 45.0,
          f.get("bridges"))
    check("risk: short layers below 8 s", f["layer_time"]["count"] >= 1 and f["layer_time"]["worst"]["estimated_s"] < 8)
    check("risk: sorted by severity", [x["severity"] for x in r["findings"]] ==
          sorted((x["severity"] for x in r["findings"]), key=m.SEVERITY_ORDER.get))
    make_gcode(clean, material="PLA", brim=5, slowdown=0, fast_flow=False, fast_travel=False, bridge=10, tiny_top=False)
    r2 = m.gcode_risk_report(clean)
    check("risk: clean file has no findings", r2["findings"] == [] and r2["layers"] == 4, r2["findings"])
    offline_bridges(d)
    make_gcode(absf, abs_e=True)
    r3 = m.gcode_risk_report(absf)
    check("risk: M82 absolute E = M83 relative E",
          [(x["rule"], x["count"], x["worst"]) for x in r3["findings"]] ==
          [(x["rule"], x["count"], x["worst"]) for x in r["findings"]])
    arcs = list(m.gcode_moves(["G1 X10 Y0 F600", "G2 X-10 Y0 I-10 J0 E1", "G3 X-10 Y0 I10 J0"]))
    check("risk: arc lengths (half / full circle)", abs(arcs[1].length - math.pi * 10) < 1e-6
          and abs(arcs[2].length - 2 * math.pi * 10) < 1e-6, [a.length for a in arcs])
    fb = os.path.join(d, "fallback.gcode")
    make_gcode(fb, maxflow=0)
    lim = m.gcode_risk_report(fb)["limits"]
    check("risk: flow fallback when the profile sets none", lim["max_flow_mm3_s"] == 15.0
          and lim["max_flow_source"].startswith("MCP fallback for ASA"), lim)
    check("risk: max_flow argument wins", m.gcode_risk_report(risky, 25)["limits"]["max_flow_mm3_s"] == 25.0)
    b = os.path.join(d, "x.bgcode")
    open(b, "wb").write(b"GCDE" + b"\0" * 20)
    try:
        m.gcode_risk_report(b)
        check("risk: .bgcode refused", False)
    except ValueError as e:
        check("risk: .bgcode refused", "binary" in str(e))
    nolayers = os.path.join(d, "n.gcode")
    open(nolayers, "w").write("G1 X1 Y1 E1 F600\n")
    try:
        m.gcode_risk_report(nolayers)
        check("risk: non-PrusaSlicer file refused", False)
    except ValueError:
        check("risk: non-PrusaSlicer file refused", True)


# ------------------------------------------------------------------ live
# Live groups that need no PrusaSlicer window (network / files only): they also run, with --only,
# while PrusaSlicer is closed, so PrusaSlicer never has to be started just for them (start rule).
GUI_FREE_GROUPS = {"printables live", "filament db live", "inspect live", "preflight live", "verify live", "layer image live", "ranges live", "project edit live", "cut live", "filament preset live", "calibration live", "cost live"}


def printables_live():
    """Real Printables (read only + one small download into a temp folder that is removed):
    search, details of 3D Benchy (3161), the Benchy STL downloaded with confirm, size as listed.
    SKIP when Printables is not reachable."""
    import os, shutil, tempfile
    try:
        r = m.printables_search("benchy", limit=3)
    except RuntimeError as e:
        print(f"[SKIP] printables live: {e}")
        return
    check("printables live: search", r["ok"] and r["shown"] >= 1 and all(x["url"].startswith(m.PRINTABLES_WEB) for x in r["models"]), r)
    det = m.printables_model("https://www.printables.com/model/3161-3d-benchy")
    stl = next((f for f in det["files"] if f["type"] == "stl"), None)
    check("printables live: Benchy details with an STL", det["ok"] and det["id"] == "3161" and stl and det["license"], det)
    if not stl:
        return
    d = tempfile.mkdtemp(prefix="mcp_printables_")
    try:
        plan = m.printables_download("3161", files=[stl["name"]], out_dir=d)
        check("printables live: plan first", plan.get("needs_confirmation") and not os.listdir(d), plan)
        r = m.printables_download("3161", files=[stl["name"]], confirm=True, out_dir=d)
        if r.get("blocked"):
            print("[INFO] printables live: Printables asks for a browser check, no download possible")
            check("printables live: block reported with the model link, nothing written", not r["ok"]
                  and det["url"] in r["note"] and not os.listdir(d), r)
            return
        got = r["downloaded"][0]
        size_ok = bool(got.get("path")) and abs(os.path.getsize(got["path"]) / 1e6 - stl["mb"]) < 0.01
        check("printables live: STL downloaded, size as listed", r["ok"] and size_ok, r)
    finally:
        shutil.rmtree(d, ignore_errors=True)  # the test's own temp folder


def filaments_live():
    """Real PrusaSlicer profiles (read only): a CORE One HF0.4 Prusament PLA variant with
    temperatures, and the user's filament presets."""
    r = m.filament_search("prusament pla", variant="COREONE HF0.4")
    hit = next((x for x in r["filaments"] if x["name"] == "Prusament PLA @COREONE HF0.4"), None)
    if hit is None:
        print("[SKIP] filaments live: no Prusament PLA @COREONE HF0.4 profile (vendor bundle missing?)")
        return
    check("filaments live: CORE One HF0.4 profile resolved", hit.get("temperature") and hit.get("type") == "PLA"
          and hit.get("max_volumetric_speed"), hit)
    users = [x for x in m.filament_search(limit=10000)["filaments"] if x["source"] == "user"]
    print(f"[INFO] filaments live: {m.filament_search(limit=1)['total']} profiles, {len(users)} user presets")
    check("filaments live: user presets listed", m.filament_search(limit=1)["total"] > 100)


def inspect_live():
    """Newest real export: PrusaSlicer version, presets and estimates present (read only)."""
    try:
        g = m.latest_gcode()
    except FileNotFoundError:
        print("[SKIP] inspect live: no export found")
        return
    r = m.inspect_print_file(str(g))
    if not r.get("ok"):
        print(f"[SKIP] inspect live: {r.get('error')}")
        return
    check("inspect live: version, presets, estimates", (r.get("generated_by") or "").startswith("generated by PrusaSlicer")
          and r["settings"].get("printer_settings_id") and any(k.startswith("estimated printing time")
                                                               for k in r.get("estimates", {})), r)


def layer_live():
    """Layer picture of the newest real export (read only): middle layer drawn, features present,
    the PNG written; a layer by z lands on the same layer number as PrusaSlicer's ;Z: marker."""
    try:
        g = m.latest_gcode()
        m.ascii_gcode(g)
    except (FileNotFoundError, ValueError) as e:
        print(f"[SKIP] layer image live: no ASCII export ({e})")
        return
    png, info = m.layer_image(str(g))
    check("layer image live: middle layer drawn", info["ok"] and png[:4] == b"\x89PNG" and info["features"]
          and info["layer"] == max(1, info["layers"] // 2), {k: info[k] for k in ("layer", "layers", "z", "seconds")})
    # Sequential prints (several objects one after another) repeat heights: compare the height, not the number.
    n, z = m.layer_moves(str(g), z=info["z"])[:2]
    check("layer image live: z finds a layer at that height", n <= info["layer"] and abs(z - info["z"]) < 1e-6,
          (n, z, info["layer"], info["z"]))


def ranges_live():
    """Height range written into a project copy and sliced headless (no GUI): a 20 mm cube with the
    newest export's config, range 2-4 mm at 0.1 mm layer height; the G-code uses 0.1 mm there."""
    import os, tempfile
    if not m.find_prusaslicer_console():
        print("[SKIP] ranges live: prusa-slicer-console.exe not found")
        return
    try:
        cfg, _ = m.read_config_file(m.latest_gcode())
    except (FileNotFoundError, ValueError) as e:
        print(f"[SKIP] ranges live: no export with a config ({e})")
        return
    d = tempfile.mkdtemp()
    src = os.path.join(d, "cube.3mf")
    sq = [(0, 0), (20, 0), (20, 20), (0, 20)]
    bed = m.bed_rect(cfg)
    m.write_plate_3mf(src, [("cube", prism_tris(sq, 10.0))], [(0, (bed[0] + bed[2]) / 2 - 10, (bed[1] + bed[3]) / 2 - 10)], cfg)
    old = m.SLICE_DIR
    m.SLICE_DIR = m.Path(d) / "slices"
    try:
        r = m.layer_ranges_project([{"min_z": 2, "max_z": 4, "settings": {"layer_height": "0.1"}}], None, 0, src, "live",
                                   slice=True)
    finally:
        m.SLICE_DIR = old
    sl = r.get("slice", {})
    check("ranges live: copy sliced headless, verified", sl.get("ok") and (sl.get("verified") or {}).get("ok"), sl)
    check("ranges live: 0.1 mm layers inside 2-4 mm", r.get("ok") and sl.get("range_check", [{}])[0].get("ok"),
          sl.get("range_check"))
    m.SLICE_DIR = m.Path(d) / "slices"
    try:
        r = m.layer_ranges_project(None, [[0, 0.2], [4, 0.2], [5, 0.1], [6, 0.2], [10, 0.2]], 0, src, "prof", slice=True)
    finally:
        m.SLICE_DIR = old
    hs = [h for z, h in m.layer_heights_seen(r["slice"]["output"]) if 4.5 < z < 5.5] if r.get("slice", {}).get("output") else []
    # Probed 2026-11-29: PrusaSlicer follows the profile smoothly (0.2 -> 0.104 at 5 mm -> 0.2).
    check("ranges live: layer height profile followed (about 0.1 mm near 5 mm)", r.get("ok") and hs and min(hs) < 0.13
          and max(h for z, h in m.layer_heights_seen(r["slice"]["output"]) if z < 3.5) > 0.19, hs)


def project_edit_live():
    """PrusaSlicer's own CLI must understand a project_edit copy (headless, temp folder, no GUI):
    a painted seam strip moves every outer wall start into it, painted supports appear only under the
    painted overhang, a per-object setting reaches the G-code. Compared with the unpainted source."""
    import os, tempfile
    if not m.find_prusaslicer_console():
        print("[SKIP] project edit live: prusa-slicer-console.exe not found")
        return
    try:
        cfg, _ = m.read_config_file(m.latest_gcode())
    except (FileNotFoundError, ValueError) as e:
        print(f"[SKIP] project edit live: no export with a config ({e})")
        return
    cfg = dict(cfg, seam_position="nearest", support_material="0", complete_objects="0", fuzzy_skin="none",
               brim_width="0", skirts="0", ironing="0", scarf_seam_placement="nowhere")
    d = tempfile.mkdtemp()
    src = os.path.join(d, "edit.3mf")
    sq = [(0, 0), (20, 0), (20, 20), (0, 20)]
    slab = [tuple((x, y, z + 10) for x, y, z in t) for t in prism_tris(sq, 5.0)]
    stem = prism_tris([(8, 8), (12, 8), (12, 12), (8, 12)], 10.0)
    m.write_plate_3mf(src, [("cube", prism_tris(sq, 10.0)), ("tee", stem + slab)], [(0, 60, 100), (1, 120, 100)], cfg)

    def outer_starts(gcode, x0, x1):
        """Start points of the outer wall loops between x0 and x1 (first move after another feature)."""
        out, prev = [], None
        with open(gcode, encoding="utf-8", errors="replace") as fh:
            for mv in m.gcode_moves(fh):
                if m._printing(mv):
                    if mv.feature == "External perimeter" and prev != (mv.layer, mv.feature) and x0 <= mv.x <= x1:
                        out.append((mv.x - mv.dx, mv.y - mv.dy))
                    prev = (mv.layer, mv.feature)
        return out

    def support_xy(gcode):
        """Points of support extrusions."""
        with open(gcode, encoding="utf-8", errors="replace") as fh:
            return [(mv.x, mv.y) for mv in m.gcode_moves(fh) if m._printing(mv) and mv.feature.startswith("Support material")]
    old, m.SLICE_DIR = m.SLICE_DIR, m.Path(d) / "slices"
    try:
        a = m.project_edit([{"kind": "seam", "region": {"facing": "right", "y": [104, 107]}}],
                           {"fill_density": "12%"}, source=src, name="seam", slice=True)
        b = m.project_edit([{"kind": "supports", "region": {"overhang": 45, "x": [120, 127]}}],
                           {"support_material": "on", "support_material_auto": "off"}, {"perimeters": "5"}, 1, src, "sup", slice=True)
        c = m.project_edit(None, {"support_material": "on", "support_material_auto": "off"}, None, 1, src, "nosup", slice=True)
    finally:
        m.SLICE_DIR = old
    check("project edit live: copies sliced and verified", all(r.get("ok") and r["slice"].get("state") == "done" for r in (a, b, c)),
          [r.get("slice") for r in (a, b, c)])
    if not all(r.get("slice", {}).get("output") for r in (a, b, c)):
        return
    st = outer_starts(a["slice"]["output"], 59, 81)
    hit = [p for p in st if p[0] > 79 and 103 <= p[1] <= 108]
    check("project edit live: outer walls start in the painted strip", len(st) > 30 and len(hit) > 0.95 * len(st), (len(hit), len(st), st[:3]))
    sup, none = support_xy(b["slice"]["output"]), support_xy(c["slice"]["output"])
    check("project edit live: supports only where painted", sup and max(p[0] for p in sup) < 131 and not none,
          (len(sup), max((p[0] for p in sup), default=None), len(none)))
    walls = {}
    for key, r in (("5", b), ("base", c)):
        with open(r["slice"]["output"], encoding="utf-8", errors="replace") as fh:
            walls[key] = sum(mv.length for mv in m.gcode_moves(fh) if m._printing(mv) and mv.feature == "Perimeter" and mv.x > 115)
    check("project edit live: 5 perimeters on that object give more inner walls", walls["5"] > 1.5 * walls["base"], walls)


def cut_live():
    """A tube cut in two with pin holes, packed as a plate and sliced by PrusaSlicer's CLI (headless,
    temp folder): PrusaSlicer finds nothing to repair (--info: manifold), the holes are printed."""
    import os, subprocess, tempfile
    exe = m.find_prusaslicer_console()
    if not exe:
        print("[SKIP] cut live: prusa-slicer-console.exe not found")
        return
    d = tempfile.mkdtemp()
    f = os.path.join(d, "tube.stl")
    m.write_stl(f, tube_tris(20, 12, 30))
    old, m.MODEL_DIR, olds, m.SLICE_DIR = m.MODEL_DIR, m.Path(d) / "models", m.SLICE_DIR, m.Path(d) / "slices"
    try:
        r = m.model_cut(f, "z", [15], pins=2, plate=True)
        check("cut live: parts, pins and plate written", r["ok"] and r["pins"]["needed"] == 2 and os.path.exists(str(r.get("plate"))), r)
        for p in r["parts"]:
            o = subprocess.run([exe, "--datadir", os.path.join(d, "data"), "--info", p["file"]], capture_output=True, stdin=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("utf-8", "replace")
            check("cut live: PrusaSlicer reports a manifold part", "manifold = yes" in o and "open_edges" not in o, o)
        s_ = m.slice_file(r["plate"], None, None, dont_arrange=True)
        check("cut live: plate sliced", s_.get("ok") and s_.get("state") == "done", s_)
    finally:
        m.MODEL_DIR, m.SLICE_DIR = old, olds


def filament_preset_live():
    """Every kind of real preset (user, system) copied into a temporary preset folder and accepted by
    PrusaSlicer's CLI; the user's real folder keeps its files."""
    import os, shutil, tempfile
    real = m.Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    if not m.find_prusaslicer_console() or not (real / "filament").is_dir():
        print("[SKIP] filament preset live: PrusaSlicer or its preset folder not found")
        return
    before = sorted((f.name, f.stat().st_mtime_ns) for f in (real / "filament").glob("*.ini"))
    d = m.Path(tempfile.mkdtemp())
    shutil.copytree(real / "vendor", d / "vendor", ignore=lambda p, n: [x for x in n if not x.endswith(".ini")])
    shutil.copytree(real / "filament", d / "filament")
    profs = m.filament_profiles(d)
    for kind in ("user", "system"):
        base = next((p["name"] for p in profs if p["source"] == kind and (kind == "user" or "COREONE" in p["name"])), None)
        if base is None:
            print(f"[SKIP] filament preset live: no {kind} preset")
            continue
        r = m.filament_preset_create(f"MCP test {kind}", base, {"temperature": "223", "filament_max_volumetric_speed": "19"}, "test", True, d)
        check(f"filament preset live: copy of a {kind} preset accepted by PrusaSlicer", r["ok"] and r["validation"].get("ok")
              and r["validation"].get("checked") == 2, (base, r))
        src, new = m.full_filament(base, d)[0], m.full_filament(f"MCP test {kind}", d)[0]
        diff = {k for k in set(src) | set(new) if src.get(k) != new.get(k)}
        check(f"filament preset live: only the wanted keys differ ({kind})", diff <= {"temperature", "filament_max_volumetric_speed", "filament_notes",
              "inherits", "filament_settings_id"}, diff)
    check("filament preset live: real preset folder untouched", before == sorted((f.name, f.stat().st_mtime_ns) for f in (real / "filament").glob("*.ini")))
    shutil.rmtree(d, ignore_errors=True)


def calibration_live():
    """All six calibration tests sliced by PrusaSlicer's CLI with the newest export's config (temp
    folder, nothing is printed): every step is found again in the finished file."""
    import os, shutil, tempfile
    if not m.find_prusaslicer_console():
        print("[SKIP] calibration live: prusa-slicer-console.exe not found")
        return
    d, old = m.Path(tempfile.mkdtemp()), m.CALIB_DIR
    m.CALIB_DIR = d
    # Slicing test only: any export will do, so the nozzle comparison is answered with 'same' here.
    get, cfg = m.prusalink_get, m.read_config_file(m.latest_gcode())[0]
    noz = float(cfg["nozzle_diameter"].split(",")[0])
    try:
        m.prusalink_get = lambda p: {"nozzle_diameter": noz + 0.2}
        w_ = m.calibration_build("max_flow")
        check("calibration live: settings for another nozzle refused", not w_["ok"] and "nozzle" in w_["error"] and not os.listdir(d), w_)
        m.prusalink_get = lambda p: {"nozzle_diameter": noz}
        for kind, n, kw in (("max_flow", 9, {"temperature": 225}), ("temperature", 8, {}), ("pressure_advance", 13, {}), ("pressure_lines", 13, {"start": 0, "end": 0.06, "step": 0.005}), ("flow_tiles", 7, {}), ("ironing", 9, {})):
            r_ = m.calibration_build(kind, **kw)
            check(f"calibration live: {kind}, {n} steps measured in the file", r_["ok"] and len(r_["steps"]) == n and all(s["ok"] for s in r_["steps"]), r_)
            print(f"[INFO] {kind}: {r_.get('estimates')} {[(s.get('value') or s.get('ironing_speed'), s.get('speed_mm_s'), s.get('full_speed_pct')) for s in r_.get('steps', [])]} "
                  f"{r_.get('config')} {r_.get('filament')} {r_.get('nozzle_mm')} {r_.get('layer_height_mm')} {r_.get('warning')}")
            if kind == "max_flow":
                check("calibration live: flow tower stays at printable speeds", max(s["speed_mm_s"] for s in r_["steps"]) < 170 / noz, r_["steps"])
        check("calibration live: only finished tests are kept", len(list(d.glob("*.gcode"))) == 6 and len(list(d.glob("*.json"))) == 6, os.listdir(d))
        check("calibration live: newest test is read", m.calibration_read(tile=5)["settings"]["ironing"] == "on")
        # Guided calibration up to the new preset, in a copy of the preset folder.
        real = m.Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
        ps = d / "ps"
        shutil.copytree(real / "vendor", ps / "vendor", ignore=lambda p, n: [x for x in n if not x.endswith(".ini")])
        shutil.copytree(real / "filament", ps / "filament")
        before = sorted(f.name for f in (real / "filament").glob("*.ini"))
        s = m.calib_session_start("quick")
        t0 = float(s["before"]["temperature"])
        for z in ({"z": 24}, {"tile": 20}):
            b_ = m.calibration_cycle("build", **({} if "z" in z else {"start": 0.01, "end": 0.03, "step": 0.002}))
            check(f"calibration live: guided test {b_.get('step')} built", b_["ok"], b_)
            check(f"calibration live: result of {b_.get('step')} taken over", m.calibration_result(**z).get("stored"))
        f_ = m.calibration_finish(name="MCP test calibrated", confirm=True, base_dir=str(ps))
        check("calibration live: new preset, control print has temperature and pressure advance", f_["ok"] and f_["validation"].get("ok")
              and f_["control_values"]["pressure_advance"] == 0.02 and f_["control_values"]["temperature"] != 0, (t0, f_))
        print(f"[INFO] calibration finish: {f_.get('results')} {f_.get('added_to_start_gcode')}")
        check("calibration live: real preset folder untouched", before == sorted(f.name for f in (real / "filament").glob("*.ini")))
    finally:
        m.CALIB_DIR, m.prusalink_get = old, get


def cost_live():
    """Cost of the newest real export (read only): time and filament from PrusaSlicer's summary,
    the script's price, total = filament + electricity."""
    try:
        g = m.latest_gcode()
        m.ascii_gcode(g)
    except (FileNotFoundError, ValueError) as e:
        print(f"[SKIP] cost live: no ASCII export ({e})")
        return
    r = m.print_cost(str(g))
    check("cost live: estimate read, script price used, total adds up", r["ok"] and r["print_time_s"] > 0
          and r["price_kwh"] == m.PRICE_KWH and abs(r["total_cost"] - (r["filament_cost"] or 0) - r["electricity_cost"]) < 0.011, r)
    print(f"[INFO] cost: {r['print_time']} {r['filament_g']} g -> filament {r['filament_cost']}, "
          f"electricity {r['electricity_cost']} ({r['energy_kwh']} kWh), total {r['total_cost']}")


def verify_live():
    """gcode_verify on the newest real export (read only): its own fill_density and perimeters are
    found, a different value is reported as a mismatch."""
    try:
        g = m.latest_gcode()
        m.ascii_gcode(g)
    except (FileNotFoundError, ValueError) as e:
        print(f"[SKIP] verify live: no ASCII export ({e})")
        return
    cfg = m.gcode_config(g)
    want = {"fill_density": cfg.get("fill_density"), "perimeters": cfg.get("perimeters")}
    r = m.gcode_verify(str(g), want)
    check("verify live: own values found", r.get("ok") and r["checked"] == 2, r)
    other = str(int(cfg.get("perimeters", "2")) + 1)
    r = m.gcode_verify(str(g), {"perimeters": other})
    check("verify live: different value = mismatch", not r["ok"] and r["mismatches"][0]["expected"] == other, r)


def preflight_live():
    """Preflight of the newest real export against the real printer (read only: GET requests and
    the local risk scan; nothing is uploaded). SKIP when the printer is not configured or not reachable."""
    try:
        st = m.link_status()
    except FileNotFoundError:
        print("[SKIP] preflight live: PrusaLink not configured")
        return
    except OSError as e:
        print(f"[SKIP] preflight live: printer not reachable ({e})")
        return
    try:
        g = m.latest_gcode()
    except FileNotFoundError:
        print("[SKIP] preflight live: no export found")
        return
    pf = m.preflight(str(g))
    names = {c["check"]: c for c in pf.get("checks", [])}
    want = {"printer idle"} | ({"file readable"} if "file readable" in names else {"filament", "nozzle", "risk report"})
    check("preflight live: every check ran with a known status", want <= set(names)
          and all(c["status"] in ("pass", "warn", "block", "unknown") for c in names.values()), pf)
    idle = (st.get("state") or "").upper() in m.PREFLIGHT_IDLE
    check("preflight live: idle check matches the printer state",
          (names["printer idle"]["status"] == "pass") == idle, {"state": st.get("state"), "check": names["printer idle"]})
    check("preflight live: ok = no blockers", pf["ok"] == (not pf["blockers"]), pf)


def live():
    """Reversible tests against the running PrusaSlicer. Each test opens fresh Slicer sessions,
    like the MCP tools do, because window handles change after page switches and writes."""
    s = m.Slicer()
    st0 = s.status()
    check("status", "project" in st0, st0.get("title"))
    if st0["modified"]:
        print("!! Project has unsaved changes before the test; final 'modified' check is informational.")
    start_view = s.view_state()

    def roundtrip(key, new, label):
        """Set key to new, check the read-back, then restore the original value and check again."""
        s1 = m.Slicer()
        g = s1.get(key)
        orig = g["value"]
        r = s1.set(key, new)
        check(f"{label}: set {key}={new}", r.get("ok"), r)
        r2 = m.Slicer().set(key, orig)
        check(f"{label}: restore {key}={orig}", r2.get("ok"), r2)

    for tab, key in (("print", "layer_height"), ("filament", "temperature[0]"), ("printer", "nozzle_diameter[0]")):
        run(f"get {key}", lambda tab=tab, key=key: check(f"get {key} ({tab})", m.Slicer().get(key)["value"] != ""))

    run("edit", lambda: roundtrip("fill_angle", "33", "edit"))
    # 1.39.1: a decimal comma (German regional settings) is written as a point, PrusaSlicer shows no dialog.
    run("edit decimal comma", lambda: roundtrip("fill_angle", "33,5", "edit decimal comma"))
    run("combo edit", lambda: (roundtrip("fill_density", "37%", "combo"),
                               check("no popup left open", not m.Slicer().popups())))
    def checkbox():
        """Toggle the first checkbox that is editable in the current profile, then restore it."""
        for k in ("overhangs", "extra_perimeters_on_overhangs", "thin_walls"):
            try:
                g = m.Slicer().get(k)
            except KeyError:
                continue
            if g["enabled"]:
                roundtrip(k, "on" if g["value"] == "off" else "off", "check")
                return
        check("check: no enabled checkbox found", False)
    run("checkbox", checkbox)

    def greyed_noop():
        """Writing the value a greyed-out field already has is a no-op success, not a refusal."""
        r = m.Slicer().set("thin_walls", m.Slicer().get("thin_walls")["value"])
        check("already-set value ok even if greyed", r.get("ok") and r.get("note") == "already set", r)
    run("greyed noop", greyed_noop)
    run("choice", lambda: roundtrip("top_fill_pattern", "Concentric"
                                    if m.Slicer().get("top_fill_pattern")["value"] != "Concentric" else "Monotonic", "choice"))

    def greyed():
        """ironing_speed is greyed out while ironing is off: set() must refuse and say so."""
        s2 = m.Slicer()
        if s2.get("ironing")["value"] == "off":
            r = s2.set("ironing_speed", "20")
            check("greyed-out refused", r.get("ok") is False and r.get("enabled") is False, r)
        else:
            check("greyed-out refused (skipped, ironing on)", True)
    run("greyed", greyed)

    def nofield():
        """A misspelled key must fail fast with suggestions (no 25 s GUI search)."""
        try:
            m.Slicer().get("gcode_substitutions_x")
            check("typo -> KeyError", False)
        except KeyError as e:
            check("typo -> KeyError with suggestion", "Did you mean" in str(e), e)
    run("typo", nofield)

    def dry():
        """dry_run reports the current value and changes nothing."""
        r = m.Slicer().set("fill_angle", "12", dry_run=True)
        check("dry_run writes nothing", r.get("dry_run") and m.Slicer().get("fill_angle")["value"] == r["before"], r)
    run("dry_run", dry)

    def presets():
        """Read the filament preset list (OCR) and match the current preset in a dry run (no switch)."""
        p = m.Slicer().list_presets("filament")
        check("list_presets filament", len(p["presets"]) >= 1, p.get("current"))
        r = m.Slicer().select_preset("filament", p["current"].replace("(modified)", "").strip(), dry_run=True)
        check("select_preset dry-run current", r.get("matched") or r.get("note"), r)
    run("presets", presets)

    def menu():
        """Menu bar readable; a risky command is held back; a safe view command runs."""
        s3 = m.Slicer(gui=False)
        items = s3.menu_items()
        check("menu items", len(items) > 30, len(items))
        r = s3.run_menu("File/Export/Export G-code")
        check("risky menu needs confirmation", r.get("needs_confirmation") or r.get("error"), r)
        r = m.Slicer().run_menu("Window/Plater Tab")
        check("safe menu runs", r.get("ok"), r)
    run("menu", menu)

    def where():
        """Index lookup without GUI: per-extruder key found via its [0] variant on the printer tab."""
        r = m.Slicer(gui=False).where("retract_length")
        check("where retract_length", r.get("tab") == "printer", r)
    run("where", where)

    def slicing():
        """Slice the plate and read the results (does not change the project)."""
        r = m.Slicer().slice()
        check("slice ok", r.get("ok"), r)
        check("slice time + filament", (r.get("time", {}).get("normal", {}).get("seconds") or 0) > 0
              and (r.get("filament_m") or 0) > 0, r)
        check("slice weight", (r.get("filament_g") or 0) > 0, r)
        check("read_slice_info same", m.Slicer().slice_info().get("filament_m") == r.get("filament_m"))
    run("slicing", slicing)

    def batches():
        """Dependency order both directions; dialog pre-check writes nothing."""
        s5 = m.Slicer()
        if s5.get("ironing")["value"] != "off":
            check("batch (skipped, ironing on)", True)
            return
        speed = s5.get("ironing_speed")["value"]
        new_speed = "21" if speed != "21" else "22"
        r = m.Slicer().apply_batch({"ironing_speed": new_speed, "ironing": "on"})
        check("batch on: controller first", r["ok"] and r["order_written"] == ["ironing", "ironing_speed"], r)
        r = m.Slicer().apply_batch({"ironing": "off", "ironing_speed": speed})
        check("batch off: dependent first", r["ok"] and r["order_written"] == ["ironing_speed", "ironing"], r)
        dens = m.Slicer().get("fill_density")["value"]
        r = m.Slicer().apply_batch({"fill_pattern": "Gyroid", "fill_density": "100%"})
        check("dialog pre-check refuses", r["ok"] is False and r.get("warnings") and r["results"] == [], r)
        check("pre-check wrote nothing", m.Slicer().get("fill_density")["value"] == dens)
    run("batches", batches)

    def reset_live():
        """Change a value, put it back with PrusaSlicer's back arrow, check value, arrow and flag.
        If the project value already differed from the saved preset, the original is set again."""
        for key, new_of in (("fill_angle", lambda v: "33" if v != "33" else "34"),
                            ("top_fill_pattern", lambda v: "Concentric" if v != "Concentric" else "Monotonic")):
            orig = m.Slicer().get(key)["value"]
            pre = m.Slicer().reset(key, dry_run=True)
            m.Slicer().set(key, new_of(orig))
            d = m.Slicer().reset(key, dry_run=True)
            check(f"reset dry run sees the change ({key})", d.get("differs_from_saved") and d.get("dry_run")
                  and m.Slicer().get(key)["value"] == new_of(orig), d)
            r = m.Slicer().reset(key)
            check(f"reset {key} with the back arrow", r.get("ok") and r["before"] == new_of(orig), r)
            if pre.get("differs_from_saved"):
                m.Slicer().set(key, orig)  # project value was not the preset value: restore it
            else:
                check(f"reset {key} = original value", m.Slicer.same(r.get("after", ""), orig), r)
            check(f"reset {key}: nothing left to reset", m.Slicer().reset(key, dry_run=True).get("note")
                  == "already equals the saved preset" or pre.get("differs_from_saved"))
        check("reset: unsaved flag as at start", m.Slicer().status()["modified"] == st0["modified"])
    run("reset", reset_live)

    def transform_live():
        """Move / scale / size object 0, then undo each with Edit > Undo: values and flag as before."""
        r0 = m.Slicer().object_transform(0, position={"x": 1}, confirm=False)
        check("transform needs confirmation", r0.get("needs_confirmation") and "position" in r0["before"], r0)
        if not st0["modified"] and not ALLOW_DIRTY:
            print("[SKIP] transform writes: PrusaSlicer keeps the unsaved marker after object changes even "
                  "when undone; run with --allow-dirty (all values are restored)")
            return
        if not st0["modified"]:
            DIRTIED.append("transform")
        before = r0["before"]
        x, sx = float(before["position"]["x"]), float(before["size"]["x"])
        for label, kw in (("move X +10 mm", {"position": {"x": x + 10}}), ("scale 110 %", {"scale": 110}),
                          ("size X +5 mm", {"size": {"x": round(sx + 5, 2)}})):
            r = m.Slicer().object_transform(0, confirm=True, **kw)
            check(f"transform {label}", r.get("ok"), r)
            for _ in range(r.get("fields_written", 0)):
                u = m.Slicer().run_menu("Edit/Undo", confirm=True)
                if not u.get("ok"):
                    break
                time.sleep(0.8)
            back = m.Slicer()._manip_values()
            check(f"undo {label}: values as before", all(m.Slicer.same(back[g][a], before[g][a])
                                                         for g in before for a in "xyz"), (u, back))
            if not all(m.Slicer.same(back[g][a], before[g][a]) for g in before for a in "xyz"):
                # Undo failed: write the original values back so the plate is as it was.
                m.Slicer().object_transform(0, position={"x": x, "y": float(before["position"]["y"])}, confirm=True)
                m.Slicer().object_transform(0, scale={a: float(before["scale"][a]) for a in "xyz"}, confirm=True)
                break
    run("transform", transform_live)

    def start_live():
        """PrusaSlicer runs: start only reports it and never launches a second instance."""
        import subprocess
        def count():
            """Number of prusa-slicer.exe processes."""
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq prusa-slicer.exe", "/NH"], capture_output=True,
                                 text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            return out.lower().count("prusa-slicer.exe")
        n0 = count()
        r = m.start_prusaslicer()
        time.sleep(2)
        check("start: running PrusaSlicer only reported", r.get("ok") and r.get("already_running")
              and not r.get("started") and count() == n0, (r, n0, count()))
    run("start", start_live)

    def snapcache_live():
        """Cached capture equals a full capture; a changed value is still seen; value restored."""
        full = m.Slicer().capture_all(fast=False)
        m.Slicer().capture_all()  # fills the cache if needed
        fast = m.Slicer().capture_all()
        d = m.Slicer()._diff(full, fast)
        check("snapcache: cached capture = full capture", d["count"] == 0 and not d["preset_changes"], d["changes"][:5])
        check("snapcache: cached capture uses the cache", fast["capture"]["fast"] and fast["capture"]["pages_cached"] > 0
              and fast["capture"]["seconds"] < full["capture"]["seconds"], (fast["capture"], full["capture"]))
        orig = full["values"]["fill_angle"]["value"]
        try:
            m.Slicer().set("fill_angle", "33" if orig != "33" else "34")
            ch = m.Slicer().capture_all()
            d2 = m.Slicer()._diff(full, ch)
            check("snapcache: change on an orange page is seen", [c["key"] for c in d2["changes"]] == ["fill_angle"],
                  (d2["changes"][:5], ch["capture"]))
        finally:
            m.Slicer().set("fill_angle", orig)
        print(f"[INFO] capture full {full['capture']['seconds']} s, cached {fast['capture']['seconds']} s")
    run("snapshot cache", snapcache_live)

    def snapshots():
        """Save, change one value, diff (exactly that one), restore, remove the test snapshot."""
        name = "mcp_selftest"
        r = m.Slicer().snapshot_save(name, "test_live.py")
        check("snapshot save", r["ok"] and r["settings"] > 300, r)
        orig = m.Slicer().get("fill_angle")["value"]
        m.Slicer().set("fill_angle", "33" if orig != "33" else "34")
        d = m.Slicer().snapshot_diff(name)
        check("snapshot diff = 1 change", d["count"] == 1 and d["changes"][0]["key"] == "fill_angle", d)
        r = m.Slicer().snapshot_restore(name)
        check("snapshot restore", r["ok"] and m.Slicer().get("fill_angle")["value"] == orig, r)
        try:
            m.Slicer._snap_path(name).unlink()
        except Exception:
            pass
    run("snapshots", snapshots)

    def changes():
        """A value changed in the filament tab is listed as differing from the saved preset."""
        r0 = m.Slicer().preset_changes(["filament"])
        before = {c["key"] for c in r0["tabs"]["filament"]["changes"]}
        orig = m.Slicer().get("filament_density")["value"]
        new = "1.23" if orig != "1.23" else "1.22"
        m.Slicer().set("filament_density", new)
        r1 = m.Slicer().preset_changes(["filament"])
        keys = {c["key"] for c in r1["tabs"]["filament"]["changes"]}
        check("preset_changes detects change", "filament_density" in keys, r1)
        m.Slicer().set("filament_density", orig)
        r2 = m.Slicer().preset_changes(["filament"])
        check("preset_changes after restore", {c["key"] for c in r2["tabs"]["filament"]["changes"]} == before, r2)
    run("preset changes", changes)

    def mode():
        """Normal mode hides avoid_crossing_perimeters; get() switches up and back."""
        s6 = m.Slicer()
        orig = s6.current_mode()
        check("mode readable", orig in m.Slicer.MODES, orig)
        if orig is None:
            return
        try:
            m.Slicer().set_mode("normal")
            g = m.Slicer().get("avoid_crossing_perimeters")
            check("hidden key read in normal mode", g.get("value") in ("on", "off") and "mode_note" in g, g)
            check("mode back to normal", m.Slicer().current_mode() == "normal")
        finally:
            m.Slicer().set_mode(orig)
        check("mode restored", m.Slicer().current_mode() == orig)
    run("mode", mode)

    def recipes():
        """Save a test recipe from current values, dry-run it (no change), remove it."""
        cur = m.Slicer().get("fill_angle")["value"]
        r = m.Slicer.recipe_save("mcp_selftest", {"fill_angle": cur}, "test")
        check("recipe save", r["ok"])
        try:
            m.Slicer.recipe_save("mcp_bad", {"fill_angel": "45"})
            check("recipe typo refused", False)
        except KeyError:
            check("recipe typo refused", True)
        d = m.Slicer().recipe_apply("mcp_selftest", dry_run=True)
        check("recipe dry run", d["plan"] == ["fill_angle"] and all(x.get("dry_run") or x.get("ok") for x in d["results"]), d)
        m.Slicer._recipe_path("mcp_selftest").unlink()
    run("recipes", recipes)

    def objects():
        """Object list rows and the selected object's info are readable."""
        r = m.Slicer().plater_objects()
        check("plater objects", r["ok"] and r["objects"] >= 1, r)
        check("selected object info", r["selected"]["info"].get("Volume") is not None or not r["selected"]["selected"], r["selected"])
    run("objects", objects)

    def printer():
        """Real printer: configured and reachable -> status; otherwise a clean, explained skip."""
        try:
            r = m.link_status()
            check("printer status", r["ok"] and r.get("state"), r)
        except FileNotFoundError:
            check("printer status (not configured: clean answer)", True)
        except OSError as e:  # URLError / timeout: configured, printer off or offline
            print(f"[SKIP] printer status: configured, but printer not reachable ({e})")
    run("printer", printer)

    def camera():
        """Real camera frame (read only). SKIP only when the camera port does not answer; if it
        answers, the frame must arrive (a failure then is a real bug, not a skip)."""
        import socket
        from urllib.parse import urlsplit
        try:
            u = urlsplit(m.camera_url())
        except FileNotFoundError:
            print("[SKIP] camera: not configured")
            return
        try:
            socket.create_connection((u.hostname, u.port or m.CAMERA_PORT), timeout=3).close()
        except OSError as e:
            print(f"[SKIP] camera: configured, but not reachable ({e})")
            return
        data, info = m.camera_snapshot(1280)
        check("camera snapshot png", data[:8] == b"\x89PNG\r\n\x1a\n" and info["width"] >= 320
              and m.Path(info["file"]).exists() and info["seconds"] < m.CAMERA_TIMEOUT_S, info)
    run("camera", camera)

    def risk_live():
        """Risk report on the newest export (read only). SKIP when it is missing or binary."""
        try:
            g = m.latest_gcode()
        except FileNotFoundError as e:
            print(f"[SKIP] gcode risk report: {e}")
            return
        if g.suffix.lower() != ".gcode":
            print(f"[SKIP] gcode risk report: newest export is {g.name} (binary)")
            return
        if b";LAYER_CHANGE" not in g.read_bytes()[:2_000_000]:
            # e.g. a calibration file generated by PrusaSlicer's tools: no print layers to rate
            print(f"[SKIP] gcode risk report: newest export {g.name} has no layer markers")
            return
        r = m.gcode_risk_report(g)
        check("gcode risk report on the newest export", r["ok"] and r["layers"] > 0 and r["config_found"]
              and all({"layer", "line"} <= set(f["worst"]) for f in r["findings"]), r.get("summary"))
    run("gcode risk live", risk_live)

    def metrics_live():
        """Metrics of the newest export (read only): filament length equals PrusaSlicer's own figure
        within 1 % (both include used_filament_compensation; T5 resolved in 1.22.1)."""
        try:
            g = m.latest_gcode()
        except FileNotFoundError as e:
            print(f"[SKIP] toolpath metrics: {e}")
            return
        if g.suffix.lower() != ".gcode":
            print(f"[SKIP] toolpath metrics: newest export is {g.name} (binary)")
            return
        if b";LAYER_CHANGE" not in g.read_bytes()[:2_000_000]:
            print(f"[SKIP] toolpath metrics: newest export {g.name} has no layer markers")
            return
        r = m.gcode_toolpath_metrics(g)
        fr = r["prusaslicer"].get("filament_ratio")
        ps_mm = m.cfg_num(r["estimates"], "filament used [mm]")
        ratio = r["total"]["filament_m"] * 1000 / ps_mm if ps_mm else None
        print(f"[INFO] toolpath metrics: filament length ratio to PrusaSlicer {ratio}")
        check("toolpath metrics: filament = PrusaSlicer +-1 %", r["ok"] and ratio is not None
              and 0.99 <= ratio <= 1.01, (r["total"], r["estimates"].get("filament used [mm]")))
        check("toolpath metrics: unretracts carry no filament",
              all(x["filament_mm3"] == 0 for x in r["features"] if x["feature"] == "Retract / unretract"), r["features"])
    run("toolpath metrics live", metrics_live)

    def control_live():
        """Real config (read only): switch state honoured without any request; one notification."""
        enabled, codes_on = m.control_policy()
        if not enabled:
            r = m.link_control("pause", confirm=True)
            check("control: real config switch off = refused", r.get("disabled"), r)
        else:
            print("[SKIP] control refusal: printer_control is switched on in prusalink.json")
        on, reason = m.notifications_state()
        check("control: real notification switches read (all on)", on, reason)
        check("control: Windows notification shown", m.show_notification("PrusaSlicer MCP test",
                                                                          "test_live.py, no action"))
    run("control", control_live)

    def shot():
        """3D view screenshot is a valid PNG of the requested width."""
        data, info = m.Slicer().screenshot("3d", 800)
        check("screenshot 3d png", data[:8] == b"\x89PNG\r\n\x1a\n" and info["width"] == 800 and len(data) > 10000, info)
    run("screenshot", shot)

    def compare():
        """One variant is sliced and compared; the original value is restored."""
        # The original is read here: rows[0] is the baseline only if the baseline sliced (a failed
        # baseline made rows[0] the variant, so the old check compared with "30").
        orig = m.Slicer().get("fill_angle")["value"]
        r = m.Slicer().compare_variants({"angle 30": {"fill_angle": "30"}})
        check("compare variants", r["ok"] and len(r["rows"]) == 2 and r["rows"][1].get("time_s"), r)
        now = m.Slicer().get("fill_angle")["value"]
        check("compare restored", r["restored"] and now == orig, (orig, now, r.get("restored")))
    run("compare", compare)

    def backup():
        """Backup into a temp folder (no save); the .3mf copy and the snapshot are removed again."""
        import tempfile
        old = m.Slicer.BACKUP_DIR
        m.Slicer.BACKUP_DIR = m.Path(tempfile.mkdtemp())
        try:
            r = m.Slicer().project_backup()
            if r.get("error", "").startswith("project file not found"):
                check("project backup (skipped: project never saved)", True)
                return
            check("project backup", r["ok"] and m.Path(r["backup"]).exists() and r["size_kb"] > 0, r)
            check("backup list", len(m.Slicer.backup_list()) == 1)
            r2 = m.Slicer().project_backup(save_first=True)
            check("save needs confirmation (or nothing to save)", r2.get("needs_confirmation") or r2.get("ok"), r2)
            for name in {r.get("snapshot"), r2.get("snapshot")} - {None}:
                m.Slicer._snap_path(name).unlink(missing_ok=True)
        finally:
            m.Slicer.BACKUP_DIR = old
    run("backup", backup)

    def selfcheck():
        """Read-only self-check passes on this PrusaSlicer."""
        r = m.Slicer().self_check()
        check("self-check", r["ok"], r.get("failed"))
    run("self-check", selfcheck)

    def diagnose_live():
        """Diagnosis reads the involved values of the open project (read only): values present,
        nothing changed, the user's page restored."""
        s = m.Slicer()
        page0, mod0 = s.current_page(), s.status()["modified"]
        r = m.diagnose_print("stringing")
        vals = {c["key"]: c.get("current") for x in r.get("causes", []) for c in x.get("changes", [])}
        check("diagnose live: current values read", r.get("ok") and r.get("live_values") == "read from the open project"
              and vals.get("temperature") and (vals.get("retract_length") or vals.get("filament_retract_length")), r)
        rk = "retract_length" if "retract_length" in vals else "filament_retract_length"
        again = m.Slicer().read_keys(["temperature", rk])
        check("diagnose live: values unchanged", again == {"temperature": vals["temperature"], rk: vals[rk]}, again)
        s2 = m.Slicer()
        check("diagnose live: page and unsaved flag as before", s2.current_page() == page0
              and s2.status()["modified"] == mod0, (page0, s2.current_page()))
    run("diagnose live", diagnose_live)

    def printability_live():
        """Printability check on the open project's saved .3mf (read only): every object checked,
        findings well-formed, in reasonable time, project untouched."""
        s = m.Slicer()
        mod0 = s.status()["modified"]
        try:
            r = m.printability()
        except FileNotFoundError as e:
            print(f"[SKIP] printability live: {e}")
            return
        fs = [f for o in r["objects"] for f in o["findings"]]
        check("printability live: objects checked", r["ok"] and r["objects"] and all(o["cuts"] > 0 for o in r["objects"]),
              {"objects": len(r["objects"]), "seconds": r["seconds"]})
        check("printability live: findings well-formed", all(f["severity"] in ("high", "medium") and f["z_from"] <= f["z_to"]
                                                              for f in fs), fs[:3])
        check("printability live: under 2 minutes, project untouched", r["seconds"] < 120
              and m.Slicer().status()["modified"] == mod0, r["seconds"])
        print(f"[INFO] printability: {[(o['name'], o['summary']) for o in r['objects']]} in {r['seconds']} s")
    run("printability live", printability_live)

    def recommend_live():
        """Recommendation on the real PrusaSlicer folder with live values (read only): a print preset
        of the right family for the active variant, current values read, nothing changed, page restored."""
        s = m.Slicer()
        page0, mod0 = s.current_page(), s.status()["modified"]
        r = m.profile_recommend("strong")
        check("recommend live: preset for the active variant", r.get("ok") and r.get("variant")
              and "STRUCTURAL" in str(r.get("print_preset")) and str(r["print_preset"]).endswith(r["variant"]), r)
        check("recommend live: current values read", r.get("live_values") == "read from the open project"
              and all("current" in x for x in r["settings"] if x["key"] in ("perimeters", "fill_density")), r["settings"])
        check("recommend live: your presets listed", any(x["your_presets_total"] >= 0 for x in r["materials"]), r["materials"])
        s2 = m.Slicer()
        check("recommend live: page and unsaved flag as before", s2.current_page() == page0
              and s2.status()["modified"] == mod0, (page0, s2.current_page()))
    run("recommend live", recommend_live)

    def ini_live():
        """.ini from the newest real export + two changes, read back by PrusaSlicer's CLI (headless,
        temporary data folder; the running PrusaSlicer and its presets are not touched)."""
        import tempfile
        if not m.find_prusaslicer_console():
            print("[SKIP] ini live: prusa-slicer-console.exe not found")
            return
        try:
            base = m.latest_gcode()
        except FileNotFoundError:
            print("[SKIP] ini live: no export found")
            return
        d = tempfile.mkdtemp()
        r = m.ini_profile("test_live", str(base), {"fill_density": "23%", "ironing": "on"}, out_dir=d)
        v = r.get("validation", {})
        check("ini live: PrusaSlicer CLI loads the file, changes read back", r["ok"] and v.get("ok")
              and v.get("checked") == 2 and v.get("loaded_keys", 0) > 300, v)
        bad = m.Path(d) / "bad.ini"
        bad.write_text(m.Path(r["file"]).read_text(encoding="utf-8").replace("fill_density = 23%", "fill_density = lots"),
                       encoding="utf-8")
        v = m.validate_ini(bad)
        check("ini live: a broken value is rejected by PrusaSlicer", not v.get("ok"), v)
    run("ini profile live", ini_live)

    run("inspect live", inspect_live)

    run("preflight live", preflight_live)

    run("verify live", verify_live)

    run("ranges live", ranges_live)

    run("project edit live", project_edit_live)

    run("cut live", cut_live)

    run("filament preset live", filament_preset_live)

    run("calibration live", calibration_live)

    run("cost live", cost_live)

    run("layer image live", layer_live)

    run("filament db live", filaments_live)

    def slicefile_live():
        """Headless CLI slice of a 20 mm cube with the newest export's config (+ one change and a
        planted post-process script that must not run): ASCII G-code with layers and estimates;
        the GUI and its project are not touched. Output in a temp folder."""
        import os, tempfile
        if not m.find_prusaslicer_console():
            print("[SKIP] slice file live: prusa-slicer-console.exe not found")
            return
        try:
            base = m.latest_gcode()
        except FileNotFoundError:
            print("[SKIP] slice file live: no export found")
            return
        d = tempfile.mkdtemp()
        marker = os.path.join(d, "POSTPROCESS_RAN.txt")
        prof = m.ini_profile("evil", str(base), {"fill_density": "17%"}, validate=False, out_dir=d)
        m._force_ini(prof["file"], {"post_process": f'cmd.exe /c echo x > "{marker}"'})
        stl = os.path.join(d, "cube.stl")
        cube_stl(stl)
        s = m.Slicer()
        mod0, title0 = s.status()["modified"], m.text(s.main)
        out = os.path.join(d, "cube.gcode")
        r = m.slice_file(stl, config=prof["file"], out=out, wait_s=110)
        check("slice file live: CLI slice ok, ASCII with layers", r.get("ok") and os.path.exists(out)
              and m.ascii_gcode(out) and ";LAYER_CHANGE" in open(out, encoding="utf-8", errors="replace").read(200000), r)
        cfg = m.gcode_config(out)
        check("slice file live: change applied, post_process empty, script not run", cfg.get("fill_density") == "17%"
              and not cfg.get("post_process") and not os.path.exists(marker), (cfg.get("fill_density"), cfg.get("post_process")))
        v = r.get("verified") or {}
        check("slice file live: result verified (ASCII forced, post_process empty)", v.get("ok")
              and {"binary_gcode", "post_process"} <= set(v.get("matched", [])), v)
        check("slice file live: estimates read", any(k.startswith("estimated printing time") for k in r.get("estimates", {})), r)
        s2 = m.Slicer()
        check("slice file live: GUI untouched", s2.status()["modified"] == mod0 and m.text(s2.main) == title0)
    run("slice file live", slicefile_live)

    def plate_live():
        """Plate with 2 x cube A + cube B on the real config (bed from the CORE One profile), sliced
        headless with --dont-arrange: 3 objects in the G-code at the packed positions, change applied.
        Output in a temp folder; the GUI is not touched."""
        import os, tempfile
        if not m.find_prusaslicer_console():
            print("[SKIP] plate live: prusa-slicer-console.exe not found")
            return
        try:
            base = m.latest_gcode()
        except FileNotFoundError:
            print("[SKIP] plate live: no export found")
            return
        d = tempfile.mkdtemp()
        a, b = os.path.join(d, "cubeA.stl"), os.path.join(d, "cubeB.stl")
        cube_stl(a, 20)
        cube_stl(b, 10)
        title0 = m.text(m.Slicer().main)
        r = m.plate_build([{"file": a, "copies": 2}, b], config=str(base), overrides={"fill_density": "21%"},
                          export="gcode", out_dir=d, wait_s=110)
        sl = r.get("slice", {})
        out = sl.get("output")
        check("plate live: plate sliced headless", r.get("ok") and out and os.path.exists(out), r)
        if not (out and os.path.exists(out)):
            return
        names = m._gcode_summary(out)[3]
        check("plate live: 3 objects in the G-code, change applied", len(names) == 3
              and m.gcode_config(out).get("fill_density") == "21%", names)
        check("plate live: slice verified incl. the plate's change", (sl.get("verified") or {}).get("ok")
              and "fill_density" in sl["verified"]["matched"], sl.get("verified"))
        items = m.read_3mf(r["file"])
        want = sorted(round(min(p[0] for t in it["triangles"] for p in t)) for it in items)
        info = m.re.search(r"^; objects_info = (.+)$", open(out, encoding="utf-8", errors="replace").read()[-400000:], m.re.M)
        got = sorted(round(min(pt[0] for pt in o["polygon"])) for o in m.json.loads(info.group(1))["objects"]) if info else []
        check("plate live: positions kept by the CLI (--dont-arrange)", got and all(abs(g - w) <= 1 for g, w in zip(got, want)),
              (got, want))
        check("plate live: GUI untouched", m.text(m.Slicer().main) == title0)
    run("plate live", plate_live)

    run("printables live", printables_live)

    def feedback():
        """Feedback saved to a temp file, found by text search; out-of-range rating refused."""
        import tempfile
        old = m.Slicer.FEEDBACK_FILE
        m.Slicer.FEEDBACK_FILE = m.Path(tempfile.mkdtemp()) / "fb.jsonl"
        try:
            r = m.Slicer().feedback_save(4, "test print", adhesion=5, issues=["stringing"])
            check("feedback save", r["ok"] and r["saved"]["settings"].get("perimeters") and r["saved"]["presets"]["filament"], r)
            check("feedback list + query", len(m.Slicer.feedback_list("stringing")) == 1 and not m.Slicer.feedback_list("warping"))
            try:
                m.Slicer().feedback_save(7)
                check("feedback rating range", False)
            except ValueError:
                check("feedback rating range", True)
        finally:
            m.Slicer.FEEDBACK_FILE = old
    run("feedback", feedback)

    def mesh_live():
        """Volume from the saved .3mf equals PrusaSlicer's Info box (selected object)."""
        try:
            r = m.Slicer(gui=False).mesh_analysis()
        except FileNotFoundError:
            check("mesh analysis (skipped: project never saved)", True)
            return
        info = m.Slicer().selected_object_info()["info"]
        v = m.Slicer._num(info.get("Volume"))
        check("mesh volume = PrusaSlicer", v is None or abs(r["objects"][0]["volume_mm3"] - v) < 0.5, (r["objects"][0], info))
        o = m.Slicer().orientation_suggest(0)
        check("orientation ranking", o["ok"] and len(o["ranking"]) >= 3 and o["best"]["score"] <= o["ranking"][-1]["score"], o["best"])
    run("mesh live", mesh_live)

    def object_live():
        """Per-object overrides (only if the open project has some): change + restore one value;
        global value read from the Plater view must stay the global one."""
        n0 = len(m.Slicer()._object_rows()[1])
        r = m.Slicer().object_overrides_live()
        objs = [(i, o) for i, o in enumerate(r["objects"]) if o["groups"]]
        check("object list rows", r["ok"] and any(x["level"] == 0 for x in r["rows"]), r["rows"])
        check("object list: layer rows are not objects", not any(x["level"] == 0 and m.re.match(r"(?i)(layers|range)\b", x["text"])
                                                                for x in r["rows"]), r["rows"])
        # object_overrides_live leaves a settings row selected (black on light blue): still read.
        n1 = len(m.Slicer()._object_rows()[1])
        check("object list: selected row still read", n1 == n0 == len(r["rows"]), (n0, n1, len(r["rows"])))
        print(f"[INFO] object overrides: {[(o['object'], {g: sorted(v) for g, v in o['groups'].items()}) for o in r['objects']]}")
        if not objs:
            check("object overrides (skipped: project has none)", True)
            return
        idx = next(x["object"] for x in r["rows"] if x["kind"] == "settings")
        grp = next(iter(objs[0][1]["groups"].values()))
        key, info = next((k, v) for k, v in grp.items() if v["type"] == "edit")
        orig = info["value"]
        num = m.Slicer._num(orig)
        new = str(int(num) - 1) if num is not None else orig
        a = m.Slicer().object_setting_set(idx, key, new)
        b = m.Slicer().object_setting_set(idx, key, orig)
        check("object override set + restore", a["ok"] and b["ok"] and b["after"] == orig, (a, b))
        g = m.Slicer().get(key)["value"]
        check("global value not taken from the Plater", g == m.Slicer().get(key, "print")["value"], g)
    run("object live", object_live)

    time.sleep(1)
    s4 = m.Slicer()
    s4.restore_view(start_view, {})  # back to plater at least
    st1 = s4.status()
    if DIRTIED:
        # Opt-in only (--allow-dirty): the values were checked, the marker is PrusaSlicer's own.
        print(f"[INFO] unsaved marker set on purpose by {DIRTIED}: project content restored, "
              "PrusaSlicer keeps the marker after object changes")
    check("project unchanged at end (modified as before)", st1["modified"] == st0["modified"] or
          bool(DIRTIED), st1["title"])
    check("no dialog left open", not s4.dialogs(), s4.dialog_info())


if __name__ == "__main__":
    print(f"SliceMate-mcp v{m.VERSION} test suite")
    offline()
    if "--offline" not in sys.argv:
        try:
            with m.GUI_LOCK:
                live()
        except m.NotRunning:
            if ONLY and ONLY <= GUI_FREE_GROUPS:
                print("PrusaSlicer is not running: only GUI-free live groups")
                for grp, fn in (("printables live", printables_live), ("filament db live", filaments_live),
                                ("inspect live", inspect_live), ("preflight live", preflight_live),
                                ("verify live", verify_live), ("layer image live", layer_live),
                                ("ranges live", ranges_live), ("project edit live", project_edit_live),
                                ("cut live", cut_live), ("filament preset live", filament_preset_live), ("calibration live", calibration_live), ("cost live", cost_live)):
                    run(grp, fn)
            else:
                check("live tests", False, "PrusaSlicer not running")
    n_ok = sum(1 for r in RESULTS if r[1])
    print(f"\nRESULT: {n_ok}/{len(RESULTS)} passed")
    for name, ok, info in RESULTS:
        if not ok:
            print(f"  FAIL {name}: {info}")
