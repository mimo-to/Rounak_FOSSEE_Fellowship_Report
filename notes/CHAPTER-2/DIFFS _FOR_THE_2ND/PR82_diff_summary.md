# PR #82 — Diff Summary & Understanding

**Repo**: `Aditya-Donde/OsdagBridge`
**PR**: https://github.com/Aditya-Donde/OsdagBridge/pull/82
**Files touched**:
1. `src/osdagbridge/desktop/ui/dialogs/tabs/sub_tabs/loading/custom_load_tab.py` (modified)
2. `src/osdagbridge/desktop/ui/widgets/custom_load_canvas.py` (new, 402 lines)

---

## 1. Overview

This PR overhauls the **Custom Load** tab of the plate-girder dialog. The static "Bridge Geometry Diagram" placeholder is replaced with a **live 2D visualization canvas** that redraws the load on the bridge as the user types. It also adds a **Magnitude** input field, a **Cross-Section / Elevation** view toggle, zoom controls, and a diagram-export button. The overall layout is reworked from a two-column row into a resizable `QSplitter` arrangement.

---

## 2. File 1 — `custom_load_tab.py` (modified)

### 2.1 Imports
- Added `QTimer` (QtCore), `QButtonGroup`, `QSplitter` (QtWidgets), and the new `CustomLoadCanvas` widget.

### 2.2 Layout restructure
- Removed `content_row` (left column + right card) and `left_column`.
- Introduced `h_splitter` (`QSplitter(Qt.Horizontal)`, handle width 8, non-collapsible) with two panes:
  - **Left pane** (`left_layout`): diagram frame, input card, saved-loads table.
  - **Right pane**: rich-text description box (was a plain "Description Box" card).
- Stretch factors 3:1 (diagram/left : description).

### 2.3 Diagram frame
- Grown from `380x130` (fixed height) to `400x300` minimum; background changed to `#f8f9fa`.
- Added **View Toggle Buttons**: `btn_cross_section` / `btn_elevation` (checkable, exclusive via `QButtonGroup`). Checked state highlights green (`#90AF13`).
- Added **canvas container** (`QGridLayout`) hosting:
  - `CustomLoadCanvas()` — the new 2D render widget.
  - A translucent **zoom overlay** (`zoom_overlay_2d`, top-right): `+`, `-`, `Reset` buttons.
- Added **Save Diagram** button — grabs the canvas pixmap and saves to a PNG via `QFileDialog`.

### 2.4 Description box (new right pane content)
- Title "Custom Load View & Configuration", separator line, and an HTML rich-text help section explaining view modes, load definition steps, and edit/delete usage.

### 2.5 Magnitude field
- New `owner.custom_load_magnitude_input` (QLineEdit, `field_width*2+8`) with a `double_range` validator (0.0 – 100000.0, 2 decimals).
- Label **unit changes per load type** in `_on_custom_load_type_changed`:
  - Point → `Magnitude (kN):`
  - Line → `Magnitude (kN/m):`
  - Area → `Magnitude (kN/m²):`
- Magnitude is **required** on save — empty value shows a Warning message box and aborts.

### 2.6 Saved-loads table
- Now **5 columns** (added `Magnitude`): Load Case | Load Type | Magnitude | Distance from Left (m) | Distance from Bearing (m).
- Magnitude rendered with unit suffix (e.g. `25 kN`, `12 kN/m`, `5 kN/m²`).
- Resize mode unified: single `setSectionResizeMode(QHeaderView.Stretch)` call for all columns.

### 2.7 Live visualization wiring
- `_schedule_update(*args)`: `QTimer.singleShot(100, self._update_visualization)` — 100 ms debounce so typing doesn't lag.
- Connected to all load inputs: case combo, case name, type combo, magnitude, and all point/line distance fields.
- `_update_visualization(*args)` builds a `load_data` dict:
  - `type`, distances (`dist_left_*`, `dist_bear_*`), `name`, `magnitude`.
  - Point: uses point distance fields. Line/Area: uses start/end fields with fallback (missing end → start).
  - Reads bridge geometry from `owner.cad_state` (`overall_bridge_width_display`, `bridge_span`), **fallback 10.0 m width / 20.0 m span**.
  - Calls `self.canvas.set_load_data(load_data, bridge_width, span_length)`.

### 2.8 Other behavior changes
- `_on_save_diagram`: QFileDialog → `canvas.grab()` → `pixmap.save(path, "PNG")` → Success message.
- `_on_view_toggled`: maps button id → `canvas.set_view("cross_section" | "elevation")`.
- Zoom buttons → `canvas.zoom_in()`, `canvas.zoom_out()`, `canvas.reset_view()`.
- `_on_edit_custom_load`: also fills magnitude field.
- `_on_delete_custom_load`: calls `clearSelection()` before refresh.
- `_clear_inputs` / save logic updated for magnitude.
- `reset_defaults`: clears inputs, disables custom-name field, clears items, refreshes table.

---

## 3. File 2 — `custom_load_canvas.py` (new)

A `QGraphicsView`-based canvas that renders the bridge cross-section / elevation and load arrows.

### 3.1 Constants / palette
- `_PALETTE` dict for colors (deck grey, load red `#D32F2F`, text, grid).
- Sizes: scene `1000x400`, deck thickness 40, margin 150, arrow length 80, girder width 4% of deck, three girders at `[0.2, 0.5, 0.8]` labeled G1/G2/G3.

### 3.2 State & API
- Defaults: `_load_data=None`, width 10.0, span 20.0, view `cross_section`.
- `set_load_data(data, bridge_width, span_length)` → stores and redraws; auto `fitInView` on first render or if width changed >1%.
- `set_view(view_mode)` → redraws with `fitInView` if mode changed.
- Zoom: `zoom_in` (1.5x), `zoom_out` (1/1.5x), `reset_view`, mouse `wheelEvent`.
- `showEvent` / `resizeEvent` → trigger redraw (fit once after show, 50 ms delayed).

### 3.3 Rendering (`draw_scene`)
- Clears scene, sets background; empty/invalid load type → `_zoom_empty` (just scene rect + fit).
- Determines physical length from view mode (width for cross-section, span for elevation).
- Clamps load coordinates to `[0, bw]`; swaps if start > end; forces minimum 0.1 extent for area loads.
- Maps meters → pixels with `scale_x = (w - 2*margin)/bw`.
- **Cross-section**: deck rectangle + 3 girder rectangles with centered labels.
- **Elevation**: deck rectangle + triangular support polygons at both ends.
- **Title**: centered (Point Load / Line Load / Area Load).
- **Load drawing**:
  - Point → single arrow + label `P = <mag> kN` + dimension line `x = <value> m`.
  - Line → horizontal bar + multiple arrows (spaced by `_LINE_ARROW_DIST`), label `w`, dimension `x₁ .. x₂`.
  - Area → semi-transparent red rectangle + dashed border + arrows, label `q`, dimension `A = x₁ – x₂`.
- Dimension lines: dashed line, solid ticks, white rounded text bubble behind centered label.
- Grid: 11 vertical gridlines + scale ruler axis with tick labels every 2nd tick.

### 3.4 Guards
- `_updating` flag prevents re-entrant redraws; `_scene.clear()` + full rebuild each draw.

---

## 4. Data flow

```
form inputs (combo/text changed)
        │  100ms QTimer debounce
        ▼
_update_visualization()  reads form + owner.cad_state (fallback 10x20)
        ▼
load_data dict {type, dist_*, name, magnitude}
        ▼
canvas.set_load_data(data, width, span) → draw_scene()
        ▼
Cross-Section view        |      Elevation view
girders + load arrows     |      supports + load arrows
```

---

## 5. Notable design decisions

| Decision | Why |
|----------|-----|
| 100 ms debounce (`QTimer.singleShot`) | Avoid redraw lag while typing |
| `fitInView` only on first render / >1% size change | Preserve user zoom while typing |
| Fallback geometry 10×20 m | Preview works before CAD state is ready |
| Magnitude required before save | Consistency with downstream load math |
| Canvas is pure view (no owner coupling) | Reusable, testable widget |
| `grab()` for Save Diagram | Simple, dependency-free PNG export |

---

## 6. Related files / open questions

- Load values and magnitude are stored per load dict but the PR does **not** touch the downstream compute/solver that consumes `custom_load_items` — verify the 5-field payload (`magnitude` added) is accepted elsewhere.
- `CustomLoadCanvas` is imported as `osdagbridge.desktop.ui.widgets.custom_load_canvas` — confirm the widgets package has `__init__.py` (implicit namespace packages make this usually fine).
