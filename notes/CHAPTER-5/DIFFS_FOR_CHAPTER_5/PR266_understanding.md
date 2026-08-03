# PR 266 — Stud Placeholder Removal + Flange Width Unit Double-Conversion Fix

## Metadata
- **PR:** #266
- **Title:** Fixes #253 — Remove hardcoded "0-500" placeholder from stud fields
- **Merge Commit:** `b30a920 Fixes #253`
- **Base → Head:** `upstream/dev` → `dev`
- **Linked Issues:** #253 (Misleading static placeholder on dynamic-range stud fields)
- **Files Changed:**
  - `src/osdagbridge/core/bridge_types/plate_girder/ui_fields_additional_input.py`
  - `src/osdagbridge/core/bridge_types/plate_girder/validator.py`

## Problem
Two issues in Shear Stud design tab:
1. **Misleading placeholder** — `KEY_DS_STUD_HEIGHT` and `KEY_DS_STUD_TRANSVERSE_SPACING` had `"placeholder": "0 - 500"`. But valid range is **dynamic** (depends on stud diameter, deck thickness, flange width). Static "0-500" misled users.
2. **Unit double-conversion bug** — Stud transverse spacing validator converted flange width to mm *twice*:
   ```python
   flange_m  = self._to_float(inputs.get(KEY_MP_GIRDER_TOP_FLANGE_WIDTH))  # already in mm!
   flange_mm = flange_m * 1000.0  # BUG: treated as meters, converted to mm
   ```
   Since `KEY_MP_GIRDER_TOP_FLANGE_WIDTH` is stored in **mm** (like all member property dimensions), this multiplied by 1000 again → `max_sp` wildly overestimated.

## Root Cause
- Placeholder copied from other fields without considering dynamic range.
- Validator author assumed flange width came in meters (like some layout fields) but member property keys are consistently mm.

## Changes (with code refs)

### 1. Remove Placeholders (`ui_fields_additional_input.py:1357`, `1374`)
```diff
- "placeholder": "0 - 500",
```
Removed from both `KEY_DS_STUD_HEIGHT` and `KEY_DS_STUD_TRANSVERSE_SPACING`. Fields are pre-filled from `defaults.py` (`"100"`). Dynamic-range fields in codebase conventionally have **no placeholder**; range shown only via validation popup.

### 2. Fix Unit Double-Conversion (`validator.py:845`)
```diff
- flange_m  = self._to_float(inputs.get(KEY_MP_GIRDER_TOP_FLANGE_WIDTH))
- flange_mm = flange_m * 1000.0 if flange_m is not None else None
+ flange_mm  = self._to_float(inputs.get(KEY_MP_GIRDER_TOP_FLANGE_WIDTH))
```
`flange_mm` now directly uses the mm value from input dict. `max_sp = flange_mm - 50 - d*(n-1)` now computes correctly.

## Why / Intent
- **No static placeholder** on dynamic fields — avoids false precision. Validation popup shows actual computed range.
- **Consistent units** — All member property dimensions (web depth, flange width, thickness) are stored in **mm**. Validator now respects that.

## Files Changed & Risk Notes
| File | Risk |
|------|------|
| `ui_fields_additional_input.py` | None. Placeholder removal only. |
| `validator.py` | Low. Fixes a logic bug; `max_sp` now correctly bounded. Existing projects with previously accepted too-large spacing will now flag correctly. |

## Cross-PR Relationships
- **PR 242** added bounds to many validator fields; this fix ensures stud spacing bounds are *correctly computed*.
- **PR 255** uses flange width in CAD; unit consistency matters there too (flange width in mm).

---

*Generated from PR diff + local codebase (commit `b30a920`)*