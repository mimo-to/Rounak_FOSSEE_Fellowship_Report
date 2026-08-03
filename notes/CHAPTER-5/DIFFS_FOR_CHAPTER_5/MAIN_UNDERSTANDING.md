# MAIN UNDERSTANDING — Chapter 5: Seven PRs Consolidated

## Executive Summary
This document consolidates understanding of **7 merged PRs** in the OsdagBridge codebase, all targeting input validation, CAD synchronization, and derived-field consistency for the Plate Girder bridge design module. The PRs span issues #199–#238, #220–#233, #253, #225.

| # | PR | Merge Commit | Primary Focus | Key Files |
|---|-----|--------------|---------------|-----------|
| 1 | **#91** | `f7e5d15`, `c69be3f`, `2d39f5e` | CAD/Solver sync (first-click stale, race, load order) | `input_dock.py`, `template_page.py`, `additional_inputs.py`, `cad_dual_view.py` |
| 2 | **#242** | `ada3998` | Validator practical-range bounds (footpath, wind, seismic, support) | `validator.py` |
| 3 | **#243** | `5acb159` | Input dock: DoubleValidator notation + silent carriageway validation | `input_dock.py` |
| 4 | **#250** | `fd490b6` | Stiffener outstand reset + `read_only:True` on temp fields | `ui_fields_additional_input.py`, `additional_inputs.py`, `common_ui_builder.py` |
| 5 | **#255** | `52d8bb7` | Custom railing/median widths reflected in CAD views | `cad_cross_section.py`, `cad_dual_view.py`, `cad_top_view.py` |
| 6 | **#266** | `b30a920` | Stud placeholder removal + flange width unit fix | `ui_fields_additional_input.py`, `validator.py` |
| 7 | **#268** | *(branch divergence)* | Thermal coeff sync from materials (refresh + read_only) | `defaults.py`, `ui_fields_additional_input.py`, `generate_results_values_builder.py` (+ noise) |

---

## Dependency Graph (Cross-PR Relationships)

```
PR 91 (CAD Sync)
    │
    ├─→ PR 243 (Silent Validation)  ──► input_dock.py:_on_field_edited
    │       QTimer defer runs AFTER silent validation
    │
    ├─→ PR 242 (Validator Bounds)     ──► validator.py bounds reused by:
    │       • PR 243 silent validation
    │       • PR 268 refresh source values
    │       • PR 255 CAD width overrides
    │
    ├─→ PR 250 (Read-Only + Stiffener) ──► ui_fields_additional_input.py schema
    │       • PR 268 ADDS refresh entries on top of read_only
    │       • PR 268 diff NOISE includes PR 250 stiffener changes
    │
    ├─→ PR 255 (CAD Width Overrides) ──► cad_dual_view.py (also touched by PR 91 dict-key fix)
    │       • PR 91 dict-key fix in same file, different method
    │
    └─→ PR 266 (Stud Unit Fix)        ──► validator.py (same file as PR 242, different block)
```

### File-Level Overlap Map
| File | PRs Touching | Notes |
|------|--------------|-------|
| `input_dock.py` | #91, #243 | #91: QTimer defer in `_on_field_edited`; #243: `_validate_field_silently` + DoubleValidator |
| `validator.py` | #242, #266 | #242: bounds for footpath/wind/seismic/support; #266: stud spacing unit fix |
| `ui_fields_additional_input.py` | #250, #266, #268 | #250: read_only; #266: placeholder removal; #268: refresh entries |
| `additional_inputs.py` | #250, #268(noise) | #250: outstand reset; #268 diff includes duplicate |
| `cad_dual_view.py` | #91, #255 | #91: dict-key fix; #255: railing/median width override |
| `cad_cross_section.py` | #255 | Width override only |
| `cad_top_view.py` | #255 | `railing_width` param usage |
| `template_page.py` | #91 | solve-before-redraw + refresh mechanism |
| `defaults.py` | #268 | Thermal defaults removed |
| `plategirderbridge.py` | #268(noise) | Stiffener off-state (from #250) |
| `generate_results_values_builder.py` | #268 | Thermal fallback |

---

## Timeline Order (Oldest → Newest by Merge Commit)
1. **PR 91** — `f7e5d15` (Defer CAD), `c69be3f` (race/load-order), `2d39f5e` (refresh)
2. **PR 242** — `ada3998` (validator bounds)
3. **PR 243** — `5acb159` (input validation + carriageway silent)
4. **PR 250** — `fd490b6` (stiffener outstand + read_only)
5. **PR 255** — `52d8bb7` (CAD railing/median width)
6. **PR 266** — `b30a920` (stud placeholder + unit)
7. **PR 268** — Branch divergence (thermal sync + PR 250 noise)

---

## Thematic Groups

### Group A: Input Validation & Correction
- **PR 242** — Expands validator with practical ranges (cross-field: footpath ≤ carriageway; lower bounds on wind/seismic).
- **PR 243** — Fixes DoubleValidator notation + adds silent auto-correction for carriageway when dependencies change.
- **PR 266** — Fixes unit bug in stud transverse spacing validator (flange width double-conversion).
- **Synergy**: PR 243's `_validate_field_silently` calls `validator.validate_basic_inputs` → automatically uses PR 242/266 bounds.

### Group B: Derived Field Consistency (Read-Only + Refresh)
- **PR 250** — Introduces `read_only:True` schema key + UI builder support; applies to 4 Temperature Load fields.
- **PR 268** — Adds schema `refresh` entries mapping `material.girder.thermal → thermal_coeff_steel`, `material.deck.thermal → thermal_coeff_rcc`. Removes hardcoded defaults.
- **PR 91** — `template_page.py:_refresh_tab` executes these refresh entries on tab switch.
- **Flow**: Material change → `working_input_dict[KEY_MATERIAL_*_THERMAL]` updated → Tab switch → Refresh copies to `KEY_TL_THERMAL_COEFF_*` → Read-only widget displays.

### Group C: CAD Synchronization
- **PR 91** — Fixes race (QTimer defer), stale first-click (solve-before-redraw), load order, dict-key bug.
- **PR 255** — Ensures custom railing/median widths (from input dict) override stock geometry in all 3 CAD views.
- **Synergy**: PR 91's `solve_extend_basic_input_dict` runs before CAD redraw → derived widths (girder spacing, overhang) are current when PR 255's override logic reads `input_dict[KEY_RL_WIDTH]`.

### Group D: Stiffener Field State
- **PR 250** — Resets outstand to `""` (blank) when intermediate stiffener toggled off; spacing → `"NA"`.
- **PR 268 (noise)** — Duplicates outstand reset + adds `plategirderbridge.py` off-state guard (`thickness=0.0`, `outstand=None`).
- **Unified behavior**: UI resets to per-field defaults; backend guards `float("")` → `0.0`/`None`.

---

## Risk Assessment

| Area | Risk | Mitigation |
|------|------|------------|
| Validator bounds (PR 242/266) | Medium — existing projects may have out-of-range values now flagged | Bounds are "practical range" not hard limits; correction is graceful |
| Silent validation (PR 243) | Low — auto-corrects without popup | Only carriageway width; guarded by widget existence |
| Read-only derived fields (PR 250/268) | Low — prevents user error | Copy still allowed; fallback in Generate Results |
| CAD width overrides (PR 255) | Low — only affects footprint display | Heights unchanged (reference-style) |
| Refresh mechanism (PR 268/91) | Low — tab-switch only | No extra signals; idempotent |

---

## Key Code Patterns Introduced

### 1. Silent Validation Helper (`input_dock.py:696-708`)
```python
def _validate_field_silently(self, key):
    widget = self._w(key)
    if not widget: return
    self._update_input_dict(key, widget.text().strip())
    result = self.validator.validate_basic_inputs(key, self.parent.input_dict)
    if result is not None:
        corrected, _ = result
        widget.blockSignals(True)
        widget.setText(str(corrected))
        widget.blockSignals(False)
        self._update_input_dict(key, str(corrected))
```
Reusable for any field where dependency change requires auto-correction.

### 2. Schema `read_only` → Qt `setReadOnly` + Style (`common_ui_builder.py:744-750`)
```python
if field_def.get("read_only"):
    field.setReadOnly(True)
    field.setEnabled(False)
    field.setStyleSheet("QLineEdit { background-color: #f2f2f2; color: #666; ... }")
```
Single source for "computed field" UX.

### 3. Schema `refresh` → Tab-Switch Sync (`template_page.py:1495-1537`, `ui_fields_additional_input.py:1155-1170`)
```python
"refresh": [
    { "widget_id": KEY_TL_THERMAL_COEFF_STEEL, "path": [KEY_MATERIAL_GIRDER_THERMAL] },
]
```
Declarative cross-tab data flow.

### 4. Deferred Signal Emission (`input_dock.py:963`)
```python
QTimer.singleShot(0, self.input_value_changed.emit)
```
Minimal fix for Qt synchronous signal ordering.

---

## Open Items / Follow-Up
1. **PR 268 `_sync_thermal_coefficients`** — Described in PR body (proactive push on material change) but not in merged diff. Consider implementing if tab-switch latency is perceptible.
2. **Stud height validator** — PR 266 removed placeholder but didn't add dynamic bounds for `KEY_DS_STUD_HEIGHT`. Validator currently only checks `None` + range 50–500 (from `defaults.py`). May need dynamic bounds like spacing.
3. **Scale/formatting in refresh** — Material thermal is `×10⁻⁶/°C` (e.g., `12.0`); Temperature Load field expects `/°C` (e.g., `12.0e-6`). Refresh copies raw; display shows placeholder. `common_ui_builder.py` `_refresh_tab` could apply `scale: 1e-6` + scientific formatting (mentioned in PR 268 description but not in diff).

---

## Per-PR File List (for Chapter 5 Appendix)

```
DIFFS_FOR_CHAPTER_5/
├── PR243_input_dock_validation.diff
├── PR243_understanding.md
├── PR242_validator_bounds.diff
├── PR242_understanding.md
├── PR250_stiffener_outstand_readonly.diff
├── PR250_understanding.md
├── PR91_cad_sync_fixes.diff
├── PR91_understanding.md
├── PR266_stud_placeholder_unit_fix.diff
├── PR266_understanding.md
├── PR255_cad_railing_median_width.diff
├── PR255_understanding.md
├── PR268_thermal_coeff_sync.diff
├── PR268_understanding.md
└── MAIN_UNDERSTANDING.md  ← THIS FILE
```

---

*Consolidated from 7 individual PR understanding docs + local codebase verification (dev branch @ `fad992c`)*