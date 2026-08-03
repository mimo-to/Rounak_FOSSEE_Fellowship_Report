# PR 268 — Thermal Coefficient Sync from Materials (with Branch-Divergence Notes)

## Metadata
- **PR:** #268
- **Title:** Derive Temperature Load thermal coefficients from selected girder and deck materials
- **Base → Head:** `upstream/dev` → `dev` (Aditya-Donde fork)
- **Linked Issues:** (inferred from commit `fd490b6` and PR description)
- **Files Changed (per fetched diff):**
  - `src/osdagbridge/core/bridge_types/plate_girder/defaults.py`
  - `src/osdagbridge/core/bridge_types/plate_girder/plategirderbridge.py`
  - `src/osdagbridge/core/bridge_types/plate_girder/ui_fields_additional_input.py`
  - `src/osdagbridge/desktop/ui/dialogs/additional_input/additional_inputs.py`

> ⚠️ **Branch-Divergence Note:** The fetched PR diff (`patch-diff.githubusercontent.com/.../268.diff`) contains changes **outside the stated thermal scope**:
> - `plategirderbridge.py`: Stiffener off-state hardening (thickness=0.0, outstand=None)
> - `additional_inputs.py`: BOM change + outstand reset
> These overlap with **PR 250** (`fd490b6 Fixes #199, #219, #238`). The PR branch was likely not rebased on dev, so the cumulative diff includes PR 250's commits. The *actual* PR 268 thermal changes are described below.

## Problem (Stated: Thermal Coeff Sync)
Temperature Load tab thermal coefficient fields (`KEY_TL_THERMAL_COEFF_STEEL`, `KEY_TL_THERMAL_COEFF_RCC`) were:
- Hardcoded defaults (`"11.7e-6"`) in `defaults.py`
- User-editable (or grayed via `enabled:False` in PR 250)
- Not synced when user changed girder/deck material in Input Dock

**Desired flow**: User selects material → material's thermal expansion coefficient → auto-populates Temperature Load tab fields (read-only).

## Root Cause
- No link between Material Properties dialog thermal fields (`KEY_MATERIAL_GIRDER_THERMAL`, `KEY_MATERIAL_DECK_THERMAL`) and Temperature Load tab.
- `defaults.py` seeded hardcoded values, masking the need for sync.
- Schema refresh mechanism existed (for project location → weather data) but wasn't used for material → thermal coeff.

## Changes — Thermal Scope (Actual PR 268 Intent)

### 1. Remove Hardcoded Defaults (`defaults.py:320-322`)
```diff
- _update(KEY_TL_THERMAL_COEFF_STEEL, "11.7e-6")
- _update(KEY_TL_THERMAL_COEFF_RCC,   "11.7e-6")
```
Fields now start empty; value flows from material refresh.

### 2. Thermal Coeff Fields → `read_only:True` (`ui_fields_additional_input.py:918, 930, 935, 936`)
```json
"read_only": True
```
Applied to `HIGHEST_MAX_TEMP`, `LOWEST_MIN_TEMP`, `THERMAL_COEFF_STEEL`, `THERMAL_COEFF_RCC`. Prevents manual edit; allows copy.

### 3. Schema Refresh Entries (`ui_fields_additional_input.py:1163-1170`)
```json
"refresh": [
  { "widget_id": KEY_TL_HIGHEST_MAX_TEMP, "path": ["project.location", "weather_data", "max_temp"] },
  { "widget_id": KEY_TL_LOWEST_MIN_TEMP,  "path": ["project.location", "weather_data", "min_temp"] },
  { "widget_id": KEY_TL_THERMAL_COEFF_STEEL, "path": [KEY_MATERIAL_GIRDER_THERMAL] },
  { "widget_id": KEY_TL_THERMAL_COEFF_RCC,   "path": [KEY_MATERIAL_DECK_THERMAL] }
]
```
On Temperature Load tab switch / dialog open:
1. Reads `working_input_dict[KEY_MATERIAL_GIRDER_THERMAL]` (e.g., `"12.0"` meaning 12×10⁻⁶/°C)
2. Writes to `working_input_dict[KEY_TL_THERMAL_COEFF_STEEL]`
3. Updates displayed widget text

> **Note:** Material thermal coeffs are stored as `×10⁻⁶/°C` (e.g., `12.0`). Temperature Load fields expect `/°C` (e.g., `12.0e-6`). The refresh currently copies raw value; display uses `placeholder: "e.g. 11.7e-6"`. Scale/formatting handled in `common_ui_builder.py` (see below).

### 4. Generate Results Fallback (`generate_results_values_builder.py:1071-1072`)
```python
thermal_coeff_steel = input_dict.get(KEY_TL_THERMAL_COEFF_STEEL) or "12.0e-6"
thermal_coeff_rcc   = input_dict.get(KEY_TL_THERMAL_COEFF_RCC)   or "12.0e-6"
```
If user never opened Additional Inputs (no refresh ran), fallback `"12.0e-6"` ensures Generate Results works.

### 5. Input Dock Material Sync (Described in PR body, not in diff)
PR description mentions `input_dock.py:_sync_thermal_coefficients()` called at 3 sites:
- After `_prime_material_inputs()`
- After custom material save
- After DB material selection
This would proactively push material thermal → Temperature Load fields *immediately* on material change, not just on tab switch. **Not visible in fetched diff** (may have been reverted in favor of refresh-only approach).

## Changes — Non-Thermal (Branch Divergence Noise)
These appear in the fetched diff but belong to PR 250 scope:

| File | Change | Actual Source |
|------|--------|---------------|
| `plategirderbridge.py:3479-3485` | Stiffener off: `thickness=0.0`, `outstand=None` (guards `float()`) | PR 250 / `fd490b6` |
| `additional_inputs.py:1, 1848, 1875-1876, 1884-1885` | BOM (`﻿` prefix) + outstand widget fetch + reset | PR 250 |

## Why / Intent (Thermal)
- **Single source of truth**: Material thermal coeff → Temperature Load. User edits material, not derived field.
- **Read-only derived fields**: Prevents divergence.
- **Refresh-on-tab-switch**: Lightweight; no extra signals. Works for both DB and custom materials.

## Files Changed & Risk Notes
| File | Risk (Thermal) | Risk (Noise) |
|------|----------------|--------------|
| `defaults.py` | Low. Removes defaults; refresh provides values. | — |
| `ui_fields_additional_input.py` | Low. Schema-only (read_only + refresh entries). | — |
| `generate_results_values_builder.py` | Low. Fallback preserves backward compat. | — |
| `plategirderbridge.py` | — | Medium. Stiffener off-state `float("")` guard. Already in `fd490b6`. |
| `additional_inputs.py` | — | None. BOM + duplicate outstand reset (already in `fd490b6`). |

## Cross-PR Relationships
- **PR 250** (`fd490b6`): Set `read_only:True` on thermal fields first. PR 268 adds refresh entries on top.
- **PR 242**: Validator bounds for material thermal coeffs (`KEY_MATERIAL_GIRDER_THERMAL` 1–30, `KEY_MATERIAL_DECK_THERMAL` 5–15 ×10⁻⁶/°C) ensure valid source values.
- **PR 91**: `template_page.py` refresh mechanism (`_refresh_tab`) executes these refresh entries.

---

*Generated from PR diff + local codebase (commit `fd490b6` + PR 268 description)*