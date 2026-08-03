# PR 243 — Input Dock: Silent Field Validation & Double Validator Notation

## Metadata
- **PR:** #243
- **Title:** Input validation and carriageway re-validation
- **Merge Commit:** `5acb159 Fixes #212, #227`
- **Base → Head:** `upstream/dev` → `dev` (Aditya-Donde fork)
- **Linked Issues:** #212 (Input validation), #227 (Carriageway re-validation)
- **Files Changed:** `src/osdagbridge/desktop/ui/docks/input_dock.py`

## Problem
Two distinct UX issues in the Input Dock:
1. **Double Validator allowed scientific notation** — `QDoubleValidator()` default accepts `1.23e-4`, which is invalid for bridge dimension fields (users expect plain decimal like `1.23`).
2. **Carriageway width silent correction missing** — When median/footpath toggles change, the carriageway width limits shift (e.g., median adds a per-side constraint). The old value might violate the new limits, but no auto-correction ran until user interacted with the field.

## Root Cause
1. `QDoubleValidator()` defaults to `ScientificNotation` mode. Bridge inputs (widths, thicknesses) should only accept standard decimal notation.
2. `_on_include_median_changed` / `_on_footpath_changed` only set `is_require_field_changed = True`, which triggers a full re-solve on *next* Additional Inputs open. No immediate validation/correction of the carriageway field occurred.

## Changes (with code refs)

### 1. Double Validator → Standard Notation (`input_dock.py:416-418`)
```python
# Before
widget.setValidator(QDoubleValidator())

# After
double_val = QDoubleValidator()
double_val.setNotation(QDoubleValidator.StandardNotation)
widget.setValidator(double_val)
```
Now rejects `1.23e-4` and accepts only `1.23` style input.

### 2. Silent Field Validation Helper (`input_dock.py:696-708`)
New method `_validate_field_silently(key)`:
- Reads current widget text
- Runs `validator.validate_basic_inputs(key, input_dict)` 
- If correction needed, **blocks signals**, sets corrected text, **unblocks signals**, updates `input_dict`
- **No popup** shown — intended for dependency-driven auto-correction

### 3. Carriageway Silent Validator (`input_dock.py:672-673`)
```python
def _validate_carriageway_width_silent(self, value=None):
    self._validate_field_silently(KEY_CARRIAGEWAY_WIDTH)
```
Wired to be called when median/footpath toggles change (via schema `on_changed`).

## Why / Intent
- **StandardNotation** prevents user confusion: bridge engineers don't use scientific notation for dimensions.
- **Silent validation** keeps the UI responsive: when a toggle (median/footpath) changes the valid range, the carriageway field auto-corrects *immediately* without annoying popup. The full re-solve still happens on next Additional Inputs open (`is_require_field_changed`).

## Files Changed & Risk Notes
| File | Risk |
|------|------|
| `input_dock.py` | Low. `_validate_field_silently` is defensive (guards `widget` existence, catches exceptions via validator). Only touches carriageway width for now. |

## Cross-PR Relationships
- **PR 91** also touches `input_dock.py:_on_field_edited` (QTimer defer). PR 243's silent validator runs *before* the deferred emit, so no conflict.
- **PR 242** adds bounds to validator (`validate_basic_inputs`); silent validation reuses those bounds automatically.

---

*Generated from PR diff + local codebase (commit `5acb159`)*