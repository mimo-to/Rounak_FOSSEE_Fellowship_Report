# PR #104 — Detailed Diff Breakdown (Analysis Progress + User Cancellation)

**Repo**: `Aditya-Donde/OsdagBridge`
**PR**: https://github.com/Aditya-Donde/OsdagBridge/pull/104
**Files touched**:
1. `src/osdagbridge/core/bridge_types/plate_girder/plategirderbridge.py` (modified)
2. `src/osdagbridge/core/utils/logger.py` (modified — stub → full singleton)
3. `src/osdagbridge/desktop/ui/dialogs/loading_popup.py` (modified — dialog rebuild)
4. `src/osdagbridge/desktop/ui/docks/log_dock.py` (modified)
5. `src/osdagbridge/desktop/ui/template_page.py` (modified)

> **Scope note**: Unlike PR #82, this PR does **not** map to any screening-task PDF section. The screening tasks cover (1) repo setup, (2) Design Check tab, (3) Custom Load 2D visualization. PR #104 is a separate platform feature: it replaces the static "Loading..." spinner with a **live 14-stage analysis progress window + user "Stop Analysis" cancellation** for the plate-girder design pipeline.

---

## 1. Overview

**Before**: the plate-girder `design()` method ran as one long sequential block. During analysis the UI showed a static spinner (`ModernLoadingDialog` + `CircularProgressWidget`) with a hard-coded `time.sleep(1)`; the user could not see what was happening or stop it.

**After**:
- `design()` is refactored into **14 numbered linear stages** orchestrated by a wrapper `_run_stage()`.
- A new **`BridgeLogger` singleton** lives in the core (no Qt dependency) and routes structured log/progress messages to any registered UI callbacks.
- The loading popup becomes an **`AnalysisProgressDialog`**: live stage name, percentage progress bar, a real-time console log pane, and a **Stop Analysis** button.
- The bottom **log dock** streams the same messages in real time and updates its window title with the progress percentage.
- A **cancellation path** threads from the Stop button → multiprocessing `Event` → poller → `bridge_logger.check_cancel()` → `RuntimeError` → caught in the UI → graceful cleanup.
- **stdout** is intercepted during design and redirected into the logger so all `print()` output appears in the log console.

---

## 2. `plategirderbridge.py` — Core Pipeline Refactor

### 2.1 New import
```python
from osdagbridge.core.utils.logger import bridge_logger
```

### 2.2 Before / After of `design()`

**Before** — a single sequential method:
1. `_resolve_optimized_bounds_to_mm()` + `_convert_girder_dims_mm_to_m()`
2. `output_dict = dict(input_dict)`
3. `_build_dtos()` + `setup_grillage()`
4. `add_dead_loads / add_live_loads / add_wind_loads / add_temperature_load`
5. `analyze()` → `create_governing_ll_load_case` → `add_seismic_loads`
6. `create_dl_ll_combination` → `create_uls_combinations` → `create_sls_combinations`
7. `_reanalyze_with_dedup()` → `create_envelope_load_case(dataset)`
8. Print design summary (header + per-girder cross-section block)
9. `_run_dcr_checks(dataset)` → `get_result_data()` → optional `dump_json`
10. `bridge_component_solver()` → `compute_load_effects_cache()` → deflection writes
11. Freeze `output_dict = MappingProxyType(...)`

**After** — `design()` becomes a thin orchestrator:
```python
bridge_logger.analysis_start()
try:
    # Pre-stage: unit conversions
    self._resolve_optimized_bounds_to_mm()
    self._convert_girder_dims_mm_to_m()
    self._run_stage("1", self._validate_inputs)
    self._run_stage("2", self._solve_bridge_layout)
    self._run_stage("3", self._stage_grillage_setup)
    self._run_stage("4A", self.add_dead_loads)
    self._run_stage("4B", self.add_live_loads)
    self._run_stage("4C", self.add_wind_loads)
    self._run_stage("4D", self.add_temperature_load)
    self._run_stage("4E", self.add_seismic_loads)
    self._run_stage("4F", self._stage_load_combinations)
    dataset = self._run_stage("4G", self._reanalyze_with_dedup)
    dataset = self.create_envelope_load_case(dataset)
    # print summary (header + per-girder block)
    self._run_stage("5", self._run_dcr_checks, dataset)
    self.result_data = self.grillage_model.get_result_data()
    if self.dump_json: dump_full_data(...)
    self.deck_design_results = self._run_stage("6", self.design_deck_slab)
    self.crossbracing_design_results = self._run_stage("7", self._stage_transverse_design)
    self.bridge_component_solver()
    self.compute_load_effects_cache()
    # deflection writes (KEY_SD_DEFL_LIVE/TOTAL.<gi>)
    self._run_stage("8", self._stage_cad_generation)
    self.output_dict = types.MappingProxyType(self.output_dict)
    bridge_logger.analysis_complete()
except Exception as e:
    bridge_logger.analysis_failed(str(e))
    raise
```

Key reordering vs. the old pipeline:
- **Input validation** is now an explicit first stage (fails fast before any model build).
- **Grillage setup** (`_build_dtos` + `setup_grillage`) split into its own stage (3).
- Loads are each a discrete stage `4A`–`4E`.
- Load combination + envelope work grouped into `4F` / `4G`.
- `bridge_component_solver()`, `compute_load_effects_cache()` and the deflection-key writes now run **after** deck slab (stage 6) and transverse (stage 7) design, just before the freeze — previously they ran after `_run_dcr_checks`. Deflection keys are still written into `output_dict` before it freezes.
- CAD generation (stage 8) is the **last** stage before the output-dict freeze.

### 2.3 New methods

**`_run_stage(stage_num, func, *args, **kwargs)`**
```python
bridge_logger.check_cancel()      # user can cancel before a stage starts
bridge_logger.stage_start(stage_num)
result = func(*args, **kwargs)
bridge_logger.stage_complete(stage_num)
return result
```
- Centralizes cancel-check + start/complete markers; returns whatever the stage function returns (e.g. `dataset`).

**`_validate_inputs()`**
- Required keys: `KEY_SPAN`, `KEY_TS_OVERALL_WIDTH`, `KEY_TS_NO_OF_GIRDERS`, `KEY_TS_GIRDER_SPACING`.
- A key counts as missing if absent, `None`, or blank after `str(...).strip()`.
- Raises `ValueError`:
  - `"Missing required input parameters: ..."`
  - `"Span must be strictly positive, got {span}."`
  - `"Minimum 2 girders required, got {n_girders}."`
  - `"Girder spacing must be positive, got {spacing}."`

**`_solve_bridge_layout()`**
- Snapshots `self.output_dict = dict(self.input_dict)` (mutable until freeze).

**`_stage_grillage_setup()`**
- Runs `_build_dtos()` + `setup_grillage()`.

**`_stage_load_combinations()`**
- Logs `sub_step`s:
  1. "Running initial analysis for live load envelope..." → `self.analyze()`
  2. "Creating governing LL load case..." → `create_governing_ll_load_case(dataset, partial_safety_factor=1.0)`
  3. "Creating DL+LL combination..." → `create_dl_ll_combination(dl_factor=1.0, ll_factor=1.0)`
  4. `check_cancel()`
  5. "Creating ULS and SLS combinations..." → `create_uls_combinations()` + `create_sls_combinations()`

**`_stage_transverse_design()`**
- `_design_cross_bracing_members()` → writes `crossbracing_design_results` + `output_dict["crossbracing_design_results"]`
- `_design_end_diaphragm_members()` → writes `end_diaphragm_design_results` + `output_dict["end_diaphragm_design_results"]`
- **Returns** `crossbracing_design_results` (so the orchestrator can capture it as `self.crossbracing_design_results`).

**`_stage_cad_generation()`**
- Lazy-imports `PlateGirderCADGenerator` from `.cad_generator`.
- `params = self.get_3d_cad_parameters()` → `sub_step("CAD parameters prepared.")`
- `self.cad_components = generator.generate(params)` → `sub_step("3D CAD components generated successfully.")`

### 2.4 Load-skip (early-return) changes

**`add_wind_loads`**
- Before: `basic_wind_speed = float(ai.get("basic_wind_speed") or 33.0)` then continued.
- After: **early return** when `basic_wind_speed == 0.0`, logging `"Wind load absent (speed=0); skipping."`. The `height_for_pz`/`terrain` parsing is moved below the guard.

**`add_temperature_load`**
- Before: `if not tl_raw: return` then a second `if tl_kN_m2 == 0.0: return`.
- After: single guard `if not tl_raw or float(tl_raw) == 0.0:` with `bridge_logger.info("Temperature load absent; skipping.")`.

### 2.5 `check_cancel()` injection points
Added to the following long-running methods so cancellation is honoured mid-pipeline:
- `add_live_loads()` (before `create_moving_vehicle_load_cases`)
- `analyze()` (before and around the grillage analyze call)
- `_run_dcr_checks()` (after the DCR engine runs, before assigning design results)
- `_design_cross_bracing_members()` (before `run_member_designs`)
- `_stage_load_combinations()` (between combinations)

### 2.6 Cleanups
- `_reanalyze_with_dedup`: removed an extra blank line (cosmetic).
- `design_deck_slab`: removed `import pprint` and the `pprint.pprint(summary, indent=4, width=120)` block; keeps the `DECK SLAB DESIGN RESULTS` separator + design-check text print.
- `__init__` area / `_export_cad_figures` area: a stray blank line added near `generate_design_report` (cosmetic).

---

## 3. `utils/logger.py` — From Stub to Full Logger

The file was a one-line stub (`"""Logging utilities (stub)"""` + `log = getLogger("osdagbridge")`). It becomes a full callback-bridge singleton.

### 3.1 `STAGE_MAP`
14 entries, `(id, name)`:
| id | name |
|----|------|
| 1 | INPUT VALIDATION |
| 2 | BRIDGE LAYOUT SOLVING |
| 3 | GRILLAGE SETUP |
| 4A | DEAD LOAD APPLICATION |
| 4B | LIVE LOAD APPLICATION |
| 4C | WIND LOAD APPLICATION |
| 4D | TEMPERATURE LOAD APPLICATION |
| 4E | SEISMIC LOAD APPLICATION |
| 4F | LOAD COMBINATION ENVELOPE |
| 4G | STRUCTURAL ANALYSIS |
| 5 | GIRDER DESIGN CHECKS |
| 6 | DECK SLAB DESIGN |
| 7 | TRANSVERSE MEMBER DESIGN |
| 8 | 3D CAD & DRAWING GENERATION |

### 3.2 Singleton
- `_instance` class attribute; `get_instance()` lazily creates one.
- Module-level `bridge_logger = BridgeLogger.get_instance()` is imported everywhere.

### 3.3 State
- `_callbacks: List[Callable[[str, str], None]]`
- `_cancel_pollers: List[Callable[[], bool]]`
- `_cancelled: bool`
- `_start_time: float`

### 3.4 Public API table
| Method | Behavior |
|--------|----------|
| `add_callback(cb)` / `remove_callback(cb)` | Register/unregister `(message, level)` receivers |
| `add_cancel_poller(p)` / `remove_cancel_poller(p)` | Register/unregister zero-arg `() -> bool` pollers |
| `info(msg)` | Emits `[ts]   msg` level `info` |
| `success(msg)` | Level `success` |
| `warning(msg)` | Level `warning`, prefixed `WARNING : ` |
| `error(msg)` | Level `error`, prefixed `ERROR : ` |
| `analysis_start()` | Resets `_cancelled=False`, records `_start_time`, emits `S T A R T I N G   A N A L Y S I S` |
| `analysis_complete()` | Emits `A N A L Y S I S   C O M P L E T E` + `TOTAL SOLUTION TIME .. : {elapsed:.2f} [SEC]` |
| `analysis_failed(reason)` | Emits `A N A L Y S I S   F A I L E D` + reason + elapsed |
| `stage_start(stage)` | Emits `STAGE {id} : {name} [{pct}%]`, then `stage_progress(idx)` |
| `stage_complete(stage)` | Emits `STAGE {id} COMPLETE [{pct}%] : {name}`, then `stage_progress(idx+1)` |
| `stage_progress(done)` | Emits `__progress__{pct}` at level `"progress"` |
| `sub_step(msg)` | Emits an indented sub-step message |
| `cancel()` | Sets `_cancelled = True` |
| `check_cancel()` | Polls all pollers; if any true → `_cancelled=True`. If `_cancelled` → reset to `False` and **raise `RuntimeError("Analysis cancelled by user")`** |

### 3.5 Progress wire protocol (important)
- `stage_progress` emits a message of the literal form **`__progress__{pct}`** with level **`"progress"`**. This is a custom channel — it is NOT the timestamped `[date] ...` format. UI parsers (`loading_popup.handle_message`, `log_dock.append_log`) special-case level `"progress"` and `int(msg.replace("__progress__", ""))`.
- Percentage math:
  - `stage_start`: `pct = int(idx / len(STAGE_MAP) * 100)` where `idx` = index in `STAGE_MAP`.
  - `stage_complete`: `pct = int((idx + 1) / len(STAGE_MAP) * 100)`.
- `_emit(raw, level)`: writes `log.info(raw)` to the stdlib logger, then dispatches `cb(raw, level)` to a **copy** of the callback list; any callback exception is swallowed (`except Exception: pass`) so one broken UI won't kill the pipeline.

### 3.6 Timestamps
- `_ts()` → `datetime.now().strftime("%Y-%m-%d %H:%M:%S")`.
- `_blank()` logs an empty line to the raw Python log only (not sent to UI callbacks — keeps the console clean).

---

## 4. `loading_popup.py` — Dialog Rebuild

### 4.1 Removed
- `CircularProgressWidget` (100×100 theme-aware arc spinner with 16ms timer).
- `ModernLoadingDialog` (framerless 220×170 static "Loading..." dialog).
- Old `run_loading_dialog_process` (polled only `stop_event` every 100ms).

### 4.2 Added — `_SpinnerLabel(QLabel)`
- 24×24, transparent; 16ms `QTimer` rotating `angle = (angle - 6) % 360`.
- `paintEvent`: green `QPen(QColor(0x90,0xAF,0x13))`, width 2.5, round cap, arc span `80*16` sixteenths-of-degree.
- `stop()` stops the timer (wired to `closeEvent`).

### 4.3 Added — `AnalysisProgressDialog(QDialog)`
Constructor takes `(cancel_event, is_light_theme=True, parent=None)`.
- Reads `bridge_logger.STAGE_MAP` for stage list; initial stage text `STAGE 1/{n} : {name}`.
- Frameless, modal=False, fixed 500×400, `WA_StyledBackground`, keeps osdag logo icon (best-effort `try/except`).

**Layout tree**:
```
AnalysisProgressDialog (QDialog) — 2px green #90AF13 frame
├─ title_row (36px, bottom green border) [draggable]
│   ├─ _SpinnerLabel
│   ├─ "Osdag" (green, bold)
│   ├─ "·"
│   ├─ "Analysis running in background"
│   └─ stretch
├─ content
│   ├─ _status_card (rounded, theme background)
│   │   ├─ _stage_lbl  ("STAGE n/14 : NAME [pct%]")
│   │   └─ _progress (QProgressBar 0..100, 6px tall, green chunk)
│   ├─ _log (QTextEdit, read-only, Courier New 8)
│   └─ btn_row → _stop_btn ("Stop Analysis", themed, hover=green)
```
- Theme colors selected by `is_light_theme` (bg `#FFFFFF`/`#2C2C2C`, fg `#1F1F1F`/`#D0D0D0`, log bg `#F8F8F8`/`#1E1E1E`, etc.).
- **Draggable** via monkey-patched `mousePressEvent`/`mouseMoveEvent` on `title_row` (records `globalPosition - frameGeometry().topLeft()`).

**`handle_message(msg, level)`**:
- `"progress"` → parse `__progress__N`, `setValue(pct)`, refresh `_stage_lbl`; `except ValueError: pass`.
- other levels → color map (`error #FF4444`, `success #00BB00`, `warning #FFA500`, default `#888888`); HTML-escapes `& < >`; appends `<span style="color:...; white-space:pre;">`; **smart scroll** (only auto-scroll if already within 15px of bottom).
- **Stage-text parsing** (regex): for lines containing `STAGE` and `:` — strip trailing `[pct%]`, strip `STAGE`/`COMPLETE`, look up the stage id in `_stage_list`, rewrite as `STAGE {idx}/{n}[ COMPLETE] : {NAME}`; update `_current_stage_text` + `_stage_lbl`. Wrapped in `try/except` with a safe fallback (`re.sub` of the trailing bracket).

**`_on_stop()`**: `self._cancel_event.set()` → label "Stopping analysis…" → disable button.

**`closeEvent`**: stops spinner, super.

### 4.4 `run_loading_dialog_process` (new signature)
`(stop_event, is_light_theme=True, label_queue=None, cancel_event=None)`:
- Creates `AnalysisProgressDialog(cancel_event, ...)`.
- 50ms `QTimer` → `check_events()`:
  - if `stop_event.is_set()` → close dialog.
  - else drain `label_queue.get_nowait()` → `dialog.handle_message(item["msg"], item["level"])`; stops on `queue.Empty` or any exception.
- `dialog.show(); app.exec()`.

### 4.5 `LoadingDialogManager`
New state:
- `label_queue` (created as `mp.Queue()` in `show()` when using a process)
- `cancel_event` (`mp.Event()`), cleared in `show()`

New methods:
- `send_message(msg, level)`: if process mode → `label_queue.put_nowait({"msg":..., "level":...})` (swallow errors); else → call `self._dialog.handle_message(msg, level)` directly.
- `is_cancelled()`: returns `self.cancel_event.is_set()`.
- `show()`: clears cancel event, passes `label_queue` + `cancel_event` to the process args.
- `hide()`: terminates process (if alive) + resets process/stop_event/label_queue; Linux in-process path hides dialog + stops `_spinner`.

---

## 5. `log_dock.py` — Live Log Dock

### 5.1 Registration
- `__init__`: after `init_ui()`, `bridge_logger.add_callback(self.append_log)`.
- `closeEvent`: `bridge_logger.remove_callback(self.append_log)` before super — prevents stale references to a destroyed widget.

### 5.2 `append_log(message, log_level="info")`
- **`"progress"` level**: parse `__progress__N`; update **window title**:
  - `pct == 0` → `"Log Window"` (+ force scroll to bottom)
  - `pct >= 100` → `"Log Window  –  Complete (100%)"`
  - else → `"Log Window  –  Analysing… {pct}%"`
  - `except ValueError: pass`; then `QApplication.processEvents()` and return.
- Color map: `error #FF0000`, `info`/`stdout_print` `#A6A6A6`, `success #008000`, `warning #FFA500`, default `#A6A6A6`.
- **HTML escaping** of the message (`&`, `<`, `>`), rendered with `white-space: pre`.
- **Smart scroll**: auto-scroll only if already within 15px of bottom; `QApplication.processEvents()` at the end to repaint live.

### 5.3 Removed
- `is_visible`, `toggle_log_dock()`, `adjust_size()`, and the `_position_log_dock()` overlay geometry logic in `template_page.py` (dock is no longer a bottom overlay; it just streams text).

---

## 6. `template_page.py` — UI Orchestration

### 6.1 New — `LoggerStdoutRedirector`
File-like wrapper around a `logger_func` + `original_stdout`:
- `write(string)`: also writes to original stdout; buffers partial lines; on `"\n"` flushes buffered complete lines to `logger_func(line)` (skipping blank lines); keeps a trailing partial line in the buffer.
- `flush()`: forwards flush + emits any remaining buffered text.
- `reconfigure(*args, **kwargs)` / `isatty()`: delegated to original stdout (best-effort), so code that calls these (e.g. Python's print machinery) keeps working.

### 6.2 New — `InputBlockerFilter(QObject)`
- `eventFilter(obj, event)`: if `obj` is (or is a descendant of) `target`, swallows (accepts + returns `True`) these event types: `MouseButtonPress/Release/DblClick`, `KeyPress/Release`, `Wheel`, `ContextMenu`, `Close`. Everything else passes through.
- Installed **globally** on `QApplication.instance()` during analysis, so the user cannot click/type into the main window while the analysis runs (the popup is a separate process).

### 6.3 `_start_loading()`
- Installs `InputBlockerFilter(self)` on the QApplication.
- `self.loading = LoadingDialogManager(); self.loading.show()`.
- `QApplication.processEvents()`.
- `QApplication.setOverrideCursor(WaitCursor)`.
- Disables `input_dock`.
- Registers `_loading_cb(msg, level)`:
  - `stdout_print` level → return early (keep popup log clean; goes to log dock only).
  - else `self.loading.send_message(msg, level)`; if `self.loading.is_cancelled()` → `bridge_logger.cancel()`.
- Registers `_cancel_poller = self.loading.is_cancelled` with `bridge_logger.add_cancel_poller(...)`.
- (Old code just did `self.setEnabled(False); time.sleep(1)`.)

### 6.4 `_finish_loading()`
- Removes the blocker filter (best-effort), resets `_blocker_filter`.
- Removes cancel poller + callback from `bridge_logger`.
- `self.loading.hide()`.
- `finally`: `QApplication.restoreOverrideCursor()`, re-enable `input_dock`, reset log dock title to `"Log Window"`.
- (Old code: `time.sleep(1)` then `setEnabled(True)`.)

### 6.5 `common_design_func(trigger, target_tab=None)`
Relevant to trigger `"Design"`:
```
_start_loading()
_cancelled = False
original_stdout = sys.stdout
sys.stdout = LoggerStdoutRedirector(
    lambda msg: bridge_logger._emit(f"[{ts}]   {msg}", "stdout_print"),
    original_stdout)
try:
    self.backend.set_input(self.input_dict)
    try:
        self.backend.design()
    finally:
        sys.stdout = original_stdout     # restore even on exception
    self.output_dock.refresh_loadcase_dropdowns()
    self.output_dock.refresh_member_dropdown()
    self.output_dock.connect_design_dropdowns()
    self.output_dock._on_design_selection_changed()
    if self.input_dock and not self.input_dock.is_locked:
        self.input_dock.toggle_lock()
    ...
    self.cad_3d_widget.render_3d_cad(self.backend.get_3d_cad_parameters())
except RuntimeError as exc:
    if "cancelled" in str(exc).lower():
        _cancelled = True
        bridge_logger.warning("Analysis was stopped by the user.")
    else:
        bridge_logger.error(f"Analysis failed: {exc}")
except Exception:
    err_trace = traceback.format_exc()
    bridge_logger.error(f"[Design Error]\n{err_trace}")
    self._finish_loading()
    if self.input_dock and self.input_dock.is_locked:
        self.input_dock.toggle_lock()
    lines = [l for l in err_trace.splitlines() if l.strip()]
    short_summary = "\n".join(lines[-2:]) if len(lines) >= 2 else err_trace
    CustomMessageBox(title="Design Error", ...).exec()
finally:
    self._finish_loading()
if not _cancelled:
    self.cad_3d_view_toggle(force_show=True)
```
Key changes vs. old:
- stdout redirect active only around `set_input` + `design()` (restored in inner `finally`).
- **Cancel** (`RuntimeError` containing "cancelled") → warning, no error box, no 3D focus.
- Non-cancel errors → still show the Critical message box with the last two non-empty traceback lines as summary.
- `_finish_loading()` runs in `finally` on every path.
- `cad_3d_view_toggle(force_show=True)` only when not cancelled.

---

## 7. Data Flow Diagrams

### 7.1 Progress (forward path)
```
design()  →  _run_stage(...)
   │  bridge_logger.stage_start("4B")  →  _emit("[ts] STAGE 4B : LIVE LOAD APPLICATION [x%]")
   │  bridge_logger.stage_progress(idx) → _emit("__progress__{pct}", "progress")
   ▼
BridgeLogger singleton
   │  dispatch to registered callbacks
   ├─ loading_popup._loading_cb → send_message(msg, level) → mp.Queue
   │     └─ (separate process) 50ms timer → dialog.handle_message()
   │           └─ progress → bar + stage label ;  info/success/warning/error → colored log
   └─ log_dock.append_log → progress → window title % ;  messages → colored console
```

### 7.2 Cancellation (reverse path)
```
"Stop Analysis" click
   ▼
dialog._on_stop → cancel_event.set()   (mp.Event, shared)
   ▼
bridge_logger.check_cancel() polls _cancel_poller (loading.is_cancelled)
   ▼  poller returns True → _cancelled=True
raise RuntimeError("Analysis cancelled by user")
   ▼
design() except → analysis_failed(reason) ; re-raise
   ▼
template_page.common_design_func except RuntimeError → _cancelled=True, warning logged
   ▼ finally: _finish_loading() (unblock input, remove pollers/blocker)
   ▼ if not _cancelled: show 3D   (skipped on cancel)
```

---

## 8. Design Decisions & Risks

| Decision | Rationale / Risk |
|----------|------------------|
| `BridgeLogger` singleton in core | Decouples backend from Qt; UI subscribes via callbacks. Risk: global mutable state; must deregister callbacks on widget close to avoid leaks (handled in `LogDock.closeEvent`). |
| `__progress__N` wire protocol | Simple string channel. Fragile if a real message ever contains `__progress__`; UI relies on exact prefix. |
| Cancel only at stage boundaries | Cheap and safe; a long stage (e.g. grillage solve) cannot be interrupted mid-solve — only before the next stage. |
| `mp.Event` + `mp.Queue` | Correct for the Windows/macOS separate-process dialog. On Linux the in-process path calls `handle_message` directly. |
| stdout redirection during design | Captures all `print()` output into the log. Risks: not thread-safe if any stage prints from another thread; must restore even on exception (inner `finally`); `reconfigure`/`isatty` forwarded so Python's print machinery doesn't break. |
| `QApplication.processEvents()` in log dock | Keeps the dock repainting during the blocking design call; can cause re-entrancy if a paint handler emits logs. |
| `InputBlockerFilter` on QApplication | Global event filter swallows input to the main window during analysis. Risk: also blocks drag onto `title_row` of popup? No — popup is a separate process/window, so it's unaffected. |
| Validation as stage 1 | Fails fast before heavy model setup; explicit `ValueError`s replace relying on later downstream failures. |
| Wind/temp skip at zero | Load absent → clean skip with a log line instead of silently computing zero loads. |
| Relocated `compute_load_effects_cache`/deflection writes | Now run after deck-slab/transverse stages, still before the output-dict freeze, so the report still sees deflection keys. |

## 9. Open Questions
1. **Thread safety of stdout redirect**: if any stage spawns worker threads that `print()`, buffered output could interleave or be lost. Verify single-threaded execution of `design()`.
2. **Process termination on error**: `hide()` calls `process.terminate()` if the dialog process is still alive — abrupt termination may skip dialog cleanup on the popup side.
3. **`_current_stage_text` sync**: stage label in the dialog derives from message parsing (regex), not from a direct stage callback — malformed messages fall back to `re.sub` stripping, which may show the raw text instead of the pretty `STAGE n/14` form.
4. **Progress % vs. stage count**: with 14 stages, `stage_start` of the first stage emits 0% and `stage_complete` of the last emits 100% — intermediate percentages are coarse (≈7% steps).
