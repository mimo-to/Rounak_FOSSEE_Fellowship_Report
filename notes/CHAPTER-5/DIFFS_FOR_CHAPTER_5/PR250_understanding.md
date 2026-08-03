# PR 250 — Stiffener Outstand Reset + Temperature Fields Read-Only

## Metadata
- **PR:** #250
- **Title:** Fixes #199, #219, #238
- **Merge Commit:** `fd490b6 Fixes #199 , #219, #238`
- **Base → Head:** `upstream/dev` → `dev`
- **Linked Issues:**
  - #199: Outstand field retained stale value after toggling intermediate stiffener off
  - #219: Thermal coeff fields `enabled:False` only grayed out, didn't prevent editing
  - #238: Temperature range fields (highest max / lowest min) should be read-only (auto-populated from IRC 6)
- **Files Changed:**
  - `src/osdagbridge/core/bridge_types/plate_girder/ui_fields_additional_input.py`
  - `src/osdagbridge/desktop/ui/dialogs/additional_input/additional_inputs.py`

## Problem
Three related UI state issues:
1. **Stiffener outstand stale value** — When user toggles "Intermediate Stiffener" from **Yes → No**, the `Outstand (mm)` field kept its old value, creating ambiguity: is it still used in design?
2. **`enabled:False` insufficient** — Temperature Load fields (highest max temp, lowest min temp, thermal coeff steel/RCC) used `"enabled": False` which only grays out the widget. Users could still focus/copy, and some screen readers treated them as editable.
3. **Auto-populated fields editable** — Project location auto-fills temperature range; thermal coeffs derive from material. Neither should be user-editable.

## Root Cause
- `_on_intermediate_stiffener_changed` only reset `SPACING → "NA"`, missed `OUTSTAND`.
- Schema used `"enabled": False` for computed fields. Qt's `setEnabled(False)` grays out but doesn't set `readOnly`.
- No `read_only` schema key existed in UI builder.

## Changes (with code refs)

### 1. Outstand Reset on Toggle Off (`additional_inputs.py:1831-1845`)
```python
# Pre-fetch both widgets
spacing_widget  = self.findChild(QWidget, KEY_MP_STIFFENER_INTERMEDIATE_SPACING)
outstand_widget = self.findChild(QWidget, KEY_MP_STIFFENER_INTERMEDIATE_OUTSTAND)

# On Yes → No:
if spacing_widget and isinstance(spacing_widget, QLineEdit):
    spacing_widget.setText("NA")
if outstand_widget and isinstance(outstand_widget, QLineEdit):
    outstand_widget.setText("")  # blank = default

# Persist to working_input_dict with member suffix
suffix = f".G{m.group(1)}.M{m.group(2)}"
self.working_input_dict[KEY_MP_STIFFENER_INTERMEDIATE_SPACING + suffix] = "NA"
self.working_input_dict[KEY_MP_STIFFENER_INTERMEDIATE_OUTSTAND + suffix] = ""
```
Each field now resets to **its own default** (spacing="NA", outstand="").

### 2. `enabled:False` → `read_only:True` (`ui_fields_additional_input.py:914-936`)
```json
// Before
{"enabled": False, ...}

// After  
{"read_only": True, ...}
```
Applied to 4 fields in Temperature Load tab:
- `KEY_TL_HIGHEST_MAX_TEMP` (line 918)
- `KEY_TL_LOWEST_MIN_TEMP` (line 930)
- `KEY_TL_THERMAL_COEFF_STEEL` (line 935)
- `KEY_TL_THERMAL_COEFF_RCC` (line 936)

### 3. UI Builder `read_only` Support (`common_ui_builder.py:744-750`)
```python
if field_def.get("read_only"):
    field.setReadOnly(True)
    field.setEnabled(False)
    field.setStyleSheet("QLineEdit { background-color: #f2f2f2; color: #666; ... }")
```
`read_only` now:
1. Sets `setReadOnly(True)` — prevents editing, allows copy
2. Sets `setEnabled(False)` — grays out
3. Applies distinct stylesheet (`#f2f2f2` bg, `#666` text)

## Why / Intent
- **Per-field defaults** eliminate ambiguity: each field returns to its semantic default.
- **`read_only` > `enabled:False`** — proper Qt semantics: read-only fields are focusable, copyable, but not editable. Accessibility friendly.
- **Auto-populated = read-only** — temperature range from IRC 6, thermal coeffs from material DB. User edits material, not derived fields.

## Files Changed & Risk Notes
| File | Risk |
|------|------|
| `ui_fields_additional_input.py` | Low. Schema-only change. |
| `additional_inputs.py` | Low. Widget fetch + reset logic. Guarded by `isinstance(QLineEdit)`. |
| `common_ui_builder.py` | Low. New `read_only` key is opt-in; existing `"enabled":False` still works. |

## Cross-PR Relationships
- **PR 268** *also* touches these same fields/read_only + adds refresh entries for thermal coeffs from material keys. PR 268 diff includes duplicate outstand reset (branch divergence noise — see PR 268 understanding).
- **PR 242** validator bounds apply to these fields when they *do* get values (e.g., thermal coeff from material refresh).

---

*Generated from PR diff + local codebase (commit `fd490b6`)*