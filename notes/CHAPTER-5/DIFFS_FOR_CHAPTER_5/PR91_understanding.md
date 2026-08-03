# PR 91 — CAD/Solver Sync Fixes (First-Click Stale, Deferred Emit, Load Order)

## Metadata
- **PR:** #91
- **Title:** CAD/solver sync fixes (first-click stale, deferred emit, load order)
- **Merge Commits:**
  - `f7e5d15 Defer CAD refresh via QTimer to let solve callbacks finish first` (input_dock.py)
  - `c69be3f resolve dict-key errors, race conditions, and loading order desync` (template_page.py + additional_inputs.py)
  - `2d39f5e update 'refresh' values on Design` (template_page.py)
- **Base → Head:** `upstream/dev` → `dev`
- **Linked Issues:** #212, #227, #232 (inferred from commit messages)
- **Files Changed:**
  - `src/osdagbridge/desktop/ui/docks/input_dock.py`
  - `src/osdagbridge/desktop/ui/template_page.py`
  - `src/osdagbridge/desktop/ui/dialogs/additional_inputs.py`
  - `src/osdagbridge/desktop/ui/docks/cad_dual_view.py` (dict-key fix)

## Problem
Four sync bugs between Homepage inputs → Layout Solver → CAD Preview:
1. **First-click stale CAD** — First interaction with a combo box (e.g., median/footpath) showed *old* girder spacing/geometry in CAD. Second click was correct.
2. **Race condition** — `input_value_changed.emit()` fired before dependent `currentTextChanged` handlers (median/footpath re-solve) completed.
3. **CAD dict-key bug** — `cad_dual_view.py` checked `if input_dict[KEY_SPAN]` (evaluates *value*) instead of `if KEY_SPAN in input_dict` (checks *key existence*), breaking homepage CAD flow.
4. **Load order desync** — Deck secondary fields (thickness, footpath) loaded *before* primary structural fields (girder spacing, count, overhang). Auto-solver callbacks from secondary fields overwrote saved girder values.

## Root Cause
- Qt signal order: `currentTextChanged` fires synchronously. `input_value_changed` (CAD trigger) emitted immediately, before other handlers could update `input_dict`.
- `update_cad_from_inputs` didn't re-solve derived layout values before redraw.
- `additional_inputs.py` initialization order was backwards.
- Dict-key check used truthiness of value instead of key membership.

## Changes (with code refs)

### 1. Deferred CAD Emit (`input_dock.py:959-963`)
```python
# Before
self._update_input_dict(key, widget)
self.input_value_changed.emit()

# After
self._update_input_dict(key, widget)
# Defer CAD refresh so all other currentTextChanged handlers
# (e.g., median/footpath re-solve callbacks) finish first.
QTimer.singleShot(0, self.input_value_changed.emit)
```
`QTimer.singleShot(0, ...)` posts to event loop, runs *after* current synchronous signal handlers complete.

### 2. Re-Solve Before CAD Redraw (`template_page.py:595-606`)
```python
# Keep CAD numeric labels in sync with homepage edits by re-solving
# derived layout values (girders/spacing/overhang/overall width) on-demand.
if self.input_dock.is_require_field_changed:
    try:
        solve_extend_basic_input_dict(self.input_dict)
        self.input_dock.is_require_field_changed = False
    except Exception:
        # If solver fails mid-edit, keep raw values for best-effort redraw.
        pass
```
Runs `solve_extend_basic_input_dict` (which recomputes girder spacing, overhang, overall width from carriageway/median/footpath) **before** `cad_comp_widget.update_from_osdag_inputs`.

### 3. Deck Init Load Order (`additional_inputs.py:148-158`)
```python
# Before: secondary deck fields first
_set_text(KEY_TS_DECK_THICKNESS, ...)
_set_text(KEY_TS_FOOTPATH_WIDTH, ...)
_set_text(KEY_TS_FOOTPATH_THICKNESS, ...)

# After: primary structural fields first
_set_text(KEY_TS_GIRDER_SPACING, "{:.2f}")
_set_text(KEY_TS_NO_OF_GIRDERS,  "{:.0f}")
_set_text(KEY_TS_DECK_OVERHANG,  "{:.2f}")
_set_text(KEY_TS_OVERALL_WIDTH,  "{:.2f}")

# Then secondary
_set_text(KEY_TS_DECK_THICKNESS,     "{:.0f}")
_set_text(KEY_TS_FOOTPATH_WIDTH,     "{:.2f}")
_set_text(KEY_TS_FOOTPATH_THICKNESS, "{:.0f}")
```
Primary fields (girder spacing, count, overhang, overall width) now populate **before** secondary deck fields. Prevents auto-solver callbacks from clobbering girder values.

### 4. CAD Dict-Key Fix (`cad_dual_view.py` — commit `c69be3f`)
```python
# Before: if input_dict[KEY_SPAN]:  # evaluates span value (falsy if 0.0)
# After:  if KEY_SPAN in input_dict:  # checks key existence
```
Fixes homepage CAD update flow when span is set but value is falsy.

## Why / Intent
- **Event-loop defer** is the minimal fix for Qt signal ordering — no architectural change.
- **Solve-before-redraw** ensures CAD always reflects *current* derived layout, not stale cached values.
- **Load order** respects dependency graph: structural → derived.

## Files Changed & Risk Notes
| File | Risk |
|------|------|
| `input_dock.py` | Low. Single `QTimer.singleShot(0)` wrapper. |
| `template_page.py` | Low. Try/except guards solver failure. Flag reset prevents double-solve. |
| `additional_inputs.py` | Low. Reordering only; same `_set_text` calls. |
| `cad_dual_view.py` | Low. Key-membership check is semantically correct. |

## Cross-PR Relationships
- **PR 243** (`_validate_field_silently`) runs *before* deferred emit — silent correction included in CAD.
- **PR 255** (`cad_dual_view.py` + `cad_cross_section.py` + `cad_top_view.py`) adds custom railing/median width overrides — same files touched.
- **PR 242** validator bounds feed into `solve_extend_basic_input_dict` inputs.

---

*Generated from PR diff + local codebase (commits `f7e5d15`, `c69be3f`, `2d39f5e`)*