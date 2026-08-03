# PR 242 — Validator: Practical-Range Bounds for Custom/Seismic/Wind/Footpath Fields

## Metadata
- **PR:** #242
- **Title:** Add missing input validators (Fixes #220, #221, #222, #226, #233)
- **Merge Commit:** `ada3998 Fixes #220, #221, #222, #226, #233`
- **Base → Head:** `upstream/dev` → `dev`
- **Linked Issues:**
  - #220: Wind load custom area bounds
  - #221: Average exposed height lower bound (0 m)
  - #222: Seismic dead/live load bounds (0–30000 kN)
  - #226: Footpath width ≤ carriageway width
  - #233: Support width validator key typo (dead code)
- **Files Changed:** `src/osdagbridge/core/bridge_types/plate_girder/validator.py`

## Problem
Five validator gaps allowed invalid values to persist silently or hit downstream errors:
1. **Wind load custom areas** (elevation/plan/frontal) had only `None` check — no min/max.
2. **Average exposed height** had upper bound (100 m) but **no lower bound** → negative accepted.
3. **Seismic custom dead/live loads** completely unbounded → absurd values possible.
4. **Footpath width** could exceed carriageway width (physically impossible).
5. **Girder support width** validator used hardcoded string with typo (`section_input` vs `section_inputs`), making it dead code.

## Root Cause
Validator (`validate_additional_inputs`) only had selective per-field checks. Newer fields (custom wind/seismic) were added without corresponding bounds. The support width key was a placeholder string never updated to the constant.

## Changes (with code refs)

### 1. Footpath width ≤ carriageway width (`validator.py:222-224`)
```python
cw = self._to_float(inputs.get(KEY_CARRIAGEWAY_WIDTH))
if cw is not None and v is not None and v > cw:
    return cw, "Footpath width is outside the practical range allowed in the software."
```
Returns carriageway width as corrected value if footpath wider.

### 2. Support width key fix (`validator.py:303`)
```python
# Before: elif key == "member_properties.girder_details.section_input.support_width":
elif key == KEY_MP_GD_SUPPORT_WIDTH:
```
Now uses the constant defined in `common.py`. Range: 150–800 mm.

### 3. Seismic custom dead/live loads 0–30000 kN (`validator.py:553-556`, `562-565`)
```python
if v < 0.0:   return 0.0, "... outside the practical range allowed in the software."
if v > 30000.0: return 30000.0, "... outside the practical range allowed in the software."
```
Applied to both `KEY_SL_DEAD_LOAD_VALUE` and `KEY_SL_LIVE_LOAD_VALUE`.

### 4. Wind average exposed height lower bound 0 (`validator.py:614`)
```python
if v < 0.0:   return 0.0, "... outside the practical range allowed in the software."
```
Previously only upper bound (100 m) existed.

### 5. Wind custom areas bounds (`validator.py:616-618`, `623-625`, `632-634`)
| Field | Min | Max | Unit |
|-------|-----|-----|------|
| `KEY_WL_SUPER_AREA_ELEV_VALUE` | 0.0 | 1000.0 | m² |
| `KEY_WL_SUPER_AREA_PLAIN_VALUE` | 0.0 | 2000.0 | m² |
| `KEY_WL_EXPOSED_FRONTAL_VALUE` | 0.0 | 500.0 | m² |

All use "outside the practical range allowed in the software" message.

## Why / Intent
- **Practical ranges** reflect real-world bridge design limits (IRC/MoRTH).
- **Consistent messaging** ("outside the practical range...") for all new bounds.
- **Key constant usage** eliminates dead code and future typo risk.

## Files Changed & Risk Notes
| File | Risk |
|------|------|
| `validator.py` | Low–Medium. Bounds are additive (only tighten). Footpath ≤ carriageway is a new cross-field dependency. Existing projects with out-of-range values will get corrected on next validation. |

## Cross-PR Relationships
- **PR 243**'s silent validator (`_validate_field_silently`) reuses these bounds automatically — carriageway change triggers footpath re-check.
- **PR 266** fixes a unit bug in stud transverse spacing (same file, different validator block).
- **PR 255** adds custom railing/median width keys to CAD; validator already had bounds for those keys (`KEY_RL_WIDTH`, `KEY_MD_WIDTH` at lines 299–306, 263–270).

---

*Generated from PR diff + local codebase (commit `ada3998`)*