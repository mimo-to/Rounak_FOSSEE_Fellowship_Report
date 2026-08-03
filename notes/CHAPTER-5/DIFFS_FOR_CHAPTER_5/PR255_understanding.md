# PR 255 — Custom Railing/Median Widths Reflected in CAD

## Metadata
- **PR:** #255
- **Title:** Fixes #225 — Custom railing/median widths in CAD footprint
- **Merge Commit:** `52d8bb7 Fixes #225`
- **Base → Head:** `upstream/dev` → `dev`
- **Linked Issues:** #225 (CAD used standard widths even when custom values provided)
- **Files Changed:**
  - `src/osdagbridge/desktop/ui/docks/cad_cross_section.py`
  - `src/osdagbridge/desktop/ui/docks/cad_dual_view.py`
  - `src/osdagbridge/desktop/ui/docks/cad_top_view.py`

## Problem
The **Typical Section Details** CAD preview (cross-section, dual-view, top-view) ignored user-entered custom railing width (`KEY_RL_WIDTH`) and median width (`KEY_MD_WIDTH`). It always used the stock geometry width from `RailingGeometry.get_geometry(type)` / `MedianGeometry.get_geometry(type)`. Custom *heights* were already handled via reference-style CAD (not rendered as separate shapes), but custom *widths* affect the deck footprint and should be visible.

## Root Cause
CAD consumer paths (`cad_cross_section.py`, `cad_dual_view.py`, `cad_top_view.py`) read railing/median geometry from type-based lookup tables. They didn't check `input_dict` for custom width overrides *after* the type-based geometry was applied.

## Changes (with code refs)

### 1. Cross-Section CAD Override (`cad_cross_section.py:624-630`, `640-644`)
```python
# Railing: after type-based geom width applied
if KEY_RL_WIDTH in input_dict:
    if input_dict[KEY_RL_WIDTH] is not None:
        params["railing_width"] = float(input_dict[KEY_RL_WIDTH]) * 1000  # m → mm

# Median: after type-based geom width applied  
if KEY_MD_WIDTH in input_dict:
    if input_dict[KEY_MD_WIDTH] is not None:
        params[KEY_MD_WIDTH] = float(input_dict[KEY_MD_WIDTH]) * 1000
```
Unit conversion: input dict stores widths in **meters**; CAD params use **mm** → `* 1000`.

### 2. Dual-View CAD Override (`cad_dual_view.py:246-250`, `265-269`)
Identical logic mirrored so both CAD consumers (cross-section tab + dual-view dock) stay consistent.

### 3. Top-View Deck Width (`cad_top_view.py:772`, `796`, `800`)
```python
# Before: hardcoded constant
RAILING_WIDTH = 375  # Standard outer width of RCC railing in mm

# After: reads from params (populated by cross-section/dual-view override)
railing_width = self.params.get('railing_width', 375)

# Used in compute_deck_total_width():
num_fp * (footpath_width + railing_width)  # instead of RAILING_WIDTH constant
```
Top-view now uses the same `railing_width` param (which carries the custom override if set).

## Why / Intent
- **Convention**: Custom widths → affect CAD layout/footprint. Custom heights → reference-style only (not separate shapes).
- **Consistency**: All three CAD views now honor `KEY_RL_WIDTH` / `KEY_MD_WIDTH` overrides.
- **Unit handling**: Input dict = meters; CAD = mm. Conversion at boundary.

## Files Changed & Risk Notes
| File | Risk |
|------|------|
| `cad_cross_section.py` | Low. Override after type-geometry. Only affects width param. |
| `cad_dual_view.py` | Low. Mirrored logic. |
| `cad_top_view.py` | Low. Constant → param lookup. Default 375 preserved. |

## Cross-PR Relationships
- **PR 91** also touches `cad_dual_view.py` (dict-key fix for `KEY_SPAN`). Changes are in different methods — no conflict.
- **PR 242** validator already had bounds for `KEY_RL_WIDTH` / `KEY_MD_WIDTH` (0–overall_width/2).
- **PR 268** thermal changes don't touch CAD.

---

*Generated from PR diff + local codebase (commit `52d8bb7`)*