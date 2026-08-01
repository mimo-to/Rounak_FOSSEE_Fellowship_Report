# PR #82 — Detailed Diff Breakdown (Task 3: Custom Load Visualization — 2D CAD)

**Repo**: `Aditya-Donde/OsdagBridge` (fork of `Nidhikhare12/OsdagBridge`, screening task)
**PR**: https://github.com/Aditya-Donde/OsdagBridge/pull/82
**Files touched**:
1. `src/osdagbridge/desktop/ui/dialogs/tabs/sub_tabs/loading/custom_load_tab.py` (modified)
2. `src/osdagbridge/desktop/ui/widgets/custom_load_canvas.py` (new, 402 lines)

> **Scope note**: This PR implements **only Task 3 — Custom Load Visualization (2D CAD)**, and **2D only** (Cross-Section + Elevation views). Task 2 (Design Check tab) is out of scope. 3D/OpenGL bonus is not attempted.

---

## 1. Task 3 Context (from `UI Screening Task.md`)

### 1.1 Where the feature lives
- Navigation path: `Additional Inputs → Loading → Custom Load tab`
- File: `OsdagBridge\src\osdagbridge\desktop\ui\dialogs\tabs\sub_tabs\loading\custom_load_tab.py`

### 1.2 Objective (spec §3.1)
Create a **dynamic 2D CAD visualization** for three custom load types. Each diagram must show the **bridge deck**, **girder(s)**, the **load symbol**, and its **position**:

| Load type | Required rendering |
|-----------|--------------------|
| **Point load** | Single downward arrow positioned at the user-specified location `x` on the span |
| **Line load** | Series of evenly spaced downward arrows + connecting horizontal line, spanning `x₁` → `x₂` |
| **Area load** | Shaded rectangular region with distributed arrows covering the loaded area, bounded by start/end coordinates |

### 1.3 Views required (spec §3.2)
- **Cross-Section View** — deck, girders, and load acting on the section (mandatory)
- **Elevation View** — load position along the span length (**optional / bonus**)
- **3D visualization** (OpenGL or equivalent) — **optional / bonus**

### 1.4 Implementation notes (spec §3.3)
- Use PySide6 widgets: `QGraphicsView` or `QPainter`
- Ensure **scale consistency** across views
- Use **clear labels** for load magnitude, position, and direction
- Visualization must **update dynamically** when load type or position values change

---

## 2. Requirement → Implementation Mapping

| # | Task requirement | Where in PR #82 it is satisfied |
|---|------------------|----------------------------------|
| 1 | Point load: single downward arrow at `x` | `custom_load_canvas.draw_scene()` → `draw_arrow(px1)` + `add_small_label("P", mag, px1)` + dimension line `x = <value> m` |
| 2 | Line load: evenly spaced arrows + horizontal line, `x₁→x₂` | `draw_arrow` loop (`num_arrows = max(2, int(dist/_LINE_ARROW_DIST)+1)`) + horizontal `QGraphicsLineItem` + label `w` + dimension `x₁ .. x₂` |
| 3 | Area load: shaded rect + distributed arrows | Translucent `QGraphicsRectItem` (`col.setAlpha(80)`) + dashed border + arrow loop + label `q` + dimension `A = x₁ – x₂` |
| 4 | Show bridge deck | `QGraphicsRectItem` deck rectangle (grey `#afafaf`, dark border) in both views |
| 5 | Show girder(s) | Cross-section: 3 girders G1/G2/G3 (positions `[0.2, 0.5, 0.8]`) with centered labels |
| 6 | Show load position | `draw_dimension_line()` — dashed dimension lines with ticks + white text bubble, under the deck |
| 7 | Cross-Section View (mandatory) | Default view (`self._view = "cross_section"`), `btn_cross_section` checked by default |
| 8 | Elevation View (bonus — **implemented**) | `set_view("elevation")` via toggle buttons; reuses same draw path with supports instead of girders |
| 9 | 3D visualization (bonus) | **Not implemented** |
| 10 | QGraphicsView | `CustomLoadCanvas(QGraphicsView)` with `QGraphicsScene`, antialiasing |
| 11 | Scale consistency across views | Single `scale_x = (w - 2*margin)/bw` mapping + `fitInView(rect, Qt.KeepAspectRatio)` on view switch |
| 12 | Clear labels: magnitude, position, direction | Magnitude → `add_small_label` with unit (kN / kN/m / kN/m²); position → `draw_dimension_line`; direction → downward arrowheads |
| 13 | Dynamic update on input change | `_schedule_update` (100ms `QTimer`) wired to all load inputs → `_update_visualization` → `canvas.set_load_data(...)` |

---

## 3. `custom_load_tab.py` — Method-by-Method

### 3.1 State attributes (added)
| Attribute | Type | Purpose |
|-----------|------|---------|
| `_editing_load_data` | dict / None | Holds the load dict being edited (loaded back into form on Edit) |
| `btn_cross_section`, `btn_elevation` | QPushButton | View-mode toggle buttons (checkable, exclusive) |
| `view_btn_group` | QButtonGroup | Enforces single-selection (id 0 = cross-section, 1 = elevation) |
| `canvas` | CustomLoadCanvas | The 2D drawing widget |
| `zoom_overlay_2d` | QWidget | Translucent overlay holding zoom buttons |
| `btn_zoom_in/out/reset` | QPushButton | Zoom controls |
| `btn_save_diagram` | QPushButton | PNG export |
| `magnitude_label` | QLabel | Label with unit suffix that changes per load type |

### 3.2 Methods

**`__init__(self, owner)`**
- Stores owner, syncs `custom_load_items` list with owner, stores schema, resets `_editing_load_data`, calls `_build_ui()`.

**`_build_ui(self)`** — the big one
- Wraps page in scroll area; creates `QSplitter(Qt.Horizontal)` (handle 8, non-collapsible).
- **Left pane**: diagram frame → canvas container (grid layout) with `CustomLoadCanvas` + zoom overlay; "Save Diagram" button row. Then the input card and the saved-loads list card.
- **Right pane**: rich-text description box ("Custom Load View & Configuration") with help HTML.
- `setStretchFactor(0, 3)` / `setStretchFactor(1, 1)`.
- Builds magnitude input (QLineEdit, double validator 0–100000, 2 decimals, width `field_width*2+8`).
- Creates 5-column `QTableWidget` (Load Case, Load Type, Magnitude, Distance from Left, Distance from Bearing); unified `QHeaderView.Stretch`.
- Wires all signals (see §3.3).
- Initial calls: `_refresh_custom_load_table()`, `_update_visualization()`.

**`_apply_validator(widget, validator_config)`**
- Applies `QDoubleValidator` (StandardNotation, range/decimal limits) to numeric line edits; skips if no config.

**`_schedule_update(*args)`**
- `QTimer.singleShot(100, self._update_visualization)` — 100ms debounce to avoid redraw lag while typing.

**`_update_visualization(*args)`**
- Reads load type (`point`/`line`/`area`), load case (name or "Custom" fallback), magnitude text.
- Builds `load_data` dict with `dist_left_start/end`, `dist_bear_start/end`:
  - Point → both start & end set to the same value.
  - Line/Area → start/end from 4 fields, with fallback: missing end → start (and vice-versa).
  - Wrapped in `try/except ValueError` (ignored) so partial/invalid input doesn't crash.
- Reads geometry: `owner.cad_state.get("overall_bridge_width_display")` / `"bridge_span"`, **fallback 10.0 × 20.0 m**.
- Calls `self.canvas.set_load_data(load_data, bridge_width, span_length)`.

**`_on_view_toggled(btn)`**
- `view_btn_group.id(btn)` → 0 = `canvas.set_view("cross_section")`, 1 = `set_view("elevation")`.

**`_on_save_diagram(self)`**
- `QFileDialog.getSaveFileName` → `self.canvas.grab()` → `pixmap.save(path, "PNG")` → Success message box.

**`_on_custom_load_type_changed(text)`**
- Switches `custom_load_stack` page (Point=0, Line/Area=1) and updates magnitude label unit:
  - Point → `Magnitude (kN):`
  - Line → `Magnitude (kN/m):`
  - Area → `Magnitude (kN/m²):`

**`_on_load_case_changed(text)`**
- Enables the custom-name input only when case == "Custom"; clears it otherwise.

**`_refresh_custom_load_table(self)`**
- Rebuilds table from `self.custom_load_items`: load case, load type, magnitude+unit, distance from left, distance from bearing. All cells read-only.

**`_on_save_custom_load(self)`**
- Collects case, type, magnitude; **requires magnitude** (else Warning box, return).
- Validates custom name; parses point or line fields (`try/except ValueError` → Warning box).
- Appends new dict to `custom_load_items`; Success box.

**`_on_edit_custom_load(self)`**
- Reads selected row index → fills combo boxes, magnitude, and point/line distance fields from the stored dict.

**`_on_delete_custom_load(self)`**
- Deletes selected rows from `custom_load_items`, calls `clearSelection()`, refreshes table, Information box.

**`_clear_inputs(self)`**
- Resets case combo to index 0, clears name, type, magnitude, and all point/line fields.

**`reset_defaults(self)`**
- `_clear_inputs()`, disables custom-name input, clears `custom_load_items`, refreshes table, resets `_editing_load_data`.

### 3.3 Signal / slot wiring table
| Signal | Slot | Purpose |
|--------|------|---------|
| `custom_load_type_combo.currentTextChanged` | `_on_custom_load_type_changed` | Switch stack page + unit label |
| `custom_load_case_combo.currentTextChanged` | `_on_load_case_changed` | Enable/disable custom name |
| all load inputs `.textChanged` / `.currentTextChanged` | `_schedule_update` | Live preview (100ms debounce) |
| `save_btn.clicked` | `_on_save_custom_load` | Save load |
| `custom_delete_btn.clicked` | `_on_delete_custom_load` | Delete selected |
| `custom_edit_btn.clicked` | `_on_edit_custom_load` | Load into form for editing |
| `view_btn_group.buttonClicked` | `_on_view_toggled` | Switch cross-section/elevation |
| `btn_save_diagram.clicked` | `_on_save_diagram` | Export PNG |
| `btn_zoom_in/out/reset.clicked` | `canvas.zoom_in/out/reset_view` | Zoom controls |

### 3.4 UI layout tree (simplified)

```
CustomLoadTab (QWidget)
└─ QScrollArea > scroll_content (QVBoxLayout)
   └─ h_splitter (QSplitter, Horizontal, 3:1)
      ├─ left_pane (QWidget)
      │  └─ left_layout (QVBoxLayout)
      │     ├─ diagram (QFrame 400x300)
      │     │  ├─ toggle_layout: [Cross-Section] [Elevation] ...stretch
      │     │  ├─ canvas_container (QGridLayout)
      │     │  │  ├─ canvas (CustomLoadCanvas)
      │     │  │  └─ zoom_overlay_2d (top-right): [+], [-], [Reset]
      │     │  └─ save_diagram_layout: ...stretch [Save Diagram]
      │     ├─ input_card (QFrame)
      │     │  ├─ all_fields_layout (load case, name, type, magnitude, distance fields)
      │     │  ├─ custom_load_stack (QStackedWidget: point / line page)
      │     │  └─ save_row: [Save Load]
      │     └─ list_card (QFrame, min height 250)
      │        ├─ controls_row: [Edit] [Delete] ...
      │        └─ table_frame > custom_load_table (5 cols)
      └─ desc_box (QFrame) — rich-text help, stretch
```

---

## 4. `custom_load_canvas.py` — Full Component Analysis

### 4.1 Class & constants

`class CustomLoadCanvas(QGraphicsView)` — pure view widget, no owner coupling.

| Constant | Value | Meaning |
|----------|-------|---------|
| `_PALETTE` | dict | colors: background `#f5f7f9`, deck `#afafaf`, deck_border `#3c3c3c`, support `#969696`, load `#D32F2F`, text `#1a1a1a`, grid `#d2d7dc` |
| `_W`, `_H` | 1000 × 400 | logical scene size |
| `_DECK_THICK` | 40.0 | deck thickness in scene units |
| `_MARGIN` | 150.0 | horizontal margin for axis labels |
| `_GRID_Y_OFFSET` | 60.0 | grid axis offset below deck bottom |
| `_DIM_Y_OFFSET` | 120.0 | dimension line offset below deck bottom |
| `_TITLE_Y` | 50.0 | title vertical position |
| `_ARROW_LEN` | 80.0 | arrow length |
| `_ARROW_HEAD_W/H` | 12/18 | arrowhead geometry |
| `_ARROW_STROKE` | 6.0 | arrow line width |
| `_GIRDER_WIDTH_FRAC` | 0.04 | girder width = 4% of deck width |
| `_GIRDER_HEIGHT_FRAC` | 1.5 | girder height = 1.5× deck thickness |
| `_GIRDER_POSITIONS` | `[0.2, 0.5, 0.8]` | girder x-fractions |
| `_GIRDER_LABELS` | `["G1","G2","G3"]` | girder labels |
| `_SUPPORT_W/H` | 40/40 | support triangle size (elevation) |
| `_LINE_ARROW_DIST` | 60.0 | arrow spacing for line/area loads |

### 4.2 State & lifecycle
- Defaults: `_load_data=None`, `_bridge_width=10.0`, `_span_length=20.0`, `_view="cross_section"`, `_last_bw=0.0`, `_first_render=True`, `_updating=False`.
- Renders: antialiasing, `FullViewportUpdate`, scroll-hand drag, `AnchorUnderMouse` transformation anchor, both scrollbars `AsNeeded`, centered alignment, transparent background.

### 4.3 Public API
| Method | Behavior |
|--------|----------|
| `set_load_data(data, width=10.0, span=20.0)` | Stores; clamps width/span > 0; `fitInView` on first render or if physical length changed >1% (`abs(bw - last)/bw > 0.01`) |
| `set_view(mode)` | Switches `_view`, redraws with `fitInView` if mode changed |
| `showEvent` | `QTimer.singleShot(50, draw_scene(fit_view=True))` — fit once after display |
| `resizeEvent` | Redraw without forced fit |
| `zoom_in` / `zoom_out` | `scale(1.5, 1.5)` / `scale(1/1.5, 1/1.5)` |
| `reset_view` | `draw_scene(fit_view=True)` |
| `wheelEvent` | Zoom in/out on wheel, `event.accept()` |

### 4.4 Rendering pipeline (`draw_scene(fit_view=False)`)
Re-entrancy guarded by `_updating` flag (`try/finally`).
1. Clear scene, set background brush.
2. **Empty/invalid state** → `_zoom_empty()` (set scene rect, fit, return).
3. Determine physical length `bw` from view (cross-section → `_bridge_width`, elevation → `_span_length`).
4. Read load coordinates: cross-section → `dist_left_*`, elevation → `dist_bear_*`; clamp to `[0, bw]`; swap if start > end; area loads get min 0.1 extent.
5. Map meters→pixels: `scale_x = (w - 2*margin)/bw`, `map_x(x) = margin + x*scale_x`.
6. `_draw_grid(...)` — vertical gridlines + scale axis with labeled ticks.
7. Draw **deck** rect.
8. **Cross-section**: draw 3 girders + centered G-labels. **Elevation**: draw support triangles at both ends.
9. Draw centered **title** (Point/Line/Area Load).
10. Draw **load** by type (below).
11. Set scene rect `QRectF(0,0,w,h)`; `fitInView(KeepAspectRatio)` if requested.

### 4.5 Load rendering by type
- **Point**: single `draw_arrow(px1)`; label `P = <mag> kN`; dimension `x = <x1> m`.
- **Line**: if span < 40px → single arrow at midpoint; else horizontal bar + arrows spaced `_LINE_ARROW_DIST`; label `w`; dimension `x₁ = .. to x₂ = ..`.
- **Area**: translucent red rect (`alpha 80`), dashed border (or no pen if narrow); arrows across; label `q`; dimension `A = x₁ – x₂`.
- `draw_arrow(x)`: vertical thick line + downward arrowhead polygon.
- `add_small_label(t, mag_text, cx)`: bold red text above arrow start (`y_start - 35`), centered; combines symbol + magnitude.

### 4.6 Helpers
- **`draw_dimension_line(px1, px2, text, y_pos)`**: dashed line, solid end ticks, white rounded text bubble behind centered label (z-ordered 1/2).
- **`_draw_grid(logical_w, logical_h, bw, margin, scale_x, axis_y)`**: 11 gridlines, `grid_step_m = bw/10` (min 0.1), axis line, tick labels every 2nd tick.
- **`_zoom_empty(logical_w, logical_h)`**: empty scene rect + fit.

---

## 5. Data Flow & Integration

```
Form inputs (load case/name/type/magnitude/distances)
      │ 100ms QTimer debounce (_schedule_update)
      ▼
_update_visualization()
  - reads form values → load_data dict
  - reads owner.cad_state (overall_bridge_width_display, bridge_span)
  - fallback: 10.0 m width / 20.0 m span
      ▼
canvas.set_load_data(load_data, width, span)
      ▼
draw_scene()
  ├─ Cross-Section: girders G1/G2/G3, loads mapped by dist_left
  └─ Elevation:    supports, loads mapped by dist_bear
```

### `load_data` dict schema
| Key | Type | Set when |
|-----|------|----------|
| `type` | str | always (`point`/`line`/`area`) |
| `name` | str | always (case name or "Custom") |
| `magnitude` | str | always (text, may be empty) |
| `dist_left_start`, `dist_left_end` | float | point/line/area (left offsets) |
| `dist_bear_start`, `dist_bear_end` | float | point/line/area (bearing offsets) |

### Magnitude units
| Load type | Unit | Label |
|-----------|------|-------|
| Point | kN | `Magnitude (kN):` |
| Line | kN/m | `Magnitude (kN/m):` |
| Area | kN/m² | `Magnitude (kN/m²):` |

---

## 6. Spec Deviations & Gaps

| Item | Status | Notes |
|------|--------|-------|
| 3D / OpenGL view (bonus) | **Not done** | 2D only per scope |
| Elevation view (bonus) | **Done** | earns bonus; toggle button + support rendering |
| "Avoid unnecessary hardcoding" (task-wide note) | **Partial** | Fallback geometry `10.0 × 20.0 m`, `_GIRDER_POSITIONS`, `_MARGIN`, etc. are hardcoded; acceptable since CAD canvas has no data model |
| Magnitude field | **Added beyond spec** | Supports the "clear magnitude labels" requirement; requires magnitude before save |
| Scale consistency | **OK** | shared `scale_x` + `fitInView(KeepAspectRatio)` per view |
| Dynamic updates | **OK** | 100ms debounce on all load inputs |
| Clear labels (magnitude/position/direction) | **OK** | red arrows (direction), `P/w/q` labels + units (magnitude), dimension lines (position) |

---

## 7. Risks & Open Questions

1. **Solver compatibility**: `magnitude` was added to the saved `custom_load_items` dict — the downstream compute/solver that consumes these dicts is not touched by this PR. If the solver expects only the original keys, the extra key is harmless (Python dicts tolerate extra keys); but the solver will not use the magnitude value.
2. **Persistence**: unclear how `custom_load_items` is persisted (JSON serialization elsewhere?) — the new `magnitude` key must be included in whatever serializes/deserializes this list.
3. **HiDPI export**: `canvas.grab()` exports at widget resolution; on high-DPI screens the PNG may be lower resolution than the logical 1000×400 scene.
4. **Empty magnitude in canvas**: canvas renders `""` label when magnitude empty — shows symbol only (`P`, `w`, `q`). Save enforces magnitude, so saved loads always have it.
5. **Re-render cost**: every keystroke triggers a full scene clear + rebuild; debounced at 100ms, acceptable for a handful of items, but heavy for large scenes.

---

## 8. Deliverables cross-check (task submission, §Submission Requirements)
| Deliverable | Status |
|-------------|--------|
| Video demonstration | user-side |
| Repo link + add `osdag-admin` collaborator | user-side |
| PDF report documenting code | **this document supports it** |
| ZIP of relevant files | user-side |
| PR to `Nidhikhare12/OsdagBridge` → `screening-task-ui` | PR #82 (draft) |
