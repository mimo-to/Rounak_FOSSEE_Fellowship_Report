# PR #106 — Detailed Diff Breakdown

## IRC 6 computations add for wind and temp loads

---

## 1. PR Metadata

| Field | Value |
|-------|-------|
| **Title** | IRC 2D — *IRC 6 computations add for wind and temp loads* |
| **Repo / PR** | `Aditya-Donde/OsdagBridge` — [#106](https://github.com/Aditya-Donde/OsdagBridge/pull/106) |
| **Author** | `mhsuhail00` |
| **Base branch** | `tmp_refactor` |
| **Commits** | 1 (`5aa31f9`) |
| **Merged** | Yes — merged commit `5aa31f90808acd0cedcde9bd054bbcd5b5e47196` into `Aditya-Donde:tmp_refactor` (Jun 2, 2026) |
| **Diff size** | 150 lines, **2 files** |

### Files changed

| # | File (repo path) | Diff lines | Type |
|---|------------------|-----------|------|
| 1 | `src/osdagbridge/core/bridge_types/plate_girder/ui_fields_additional_input.py` | 1–77 | Modified |
| 2 | `src/osdagbridge/desktop/ui/dialogs/additional_input/additional_inputs.py` | 78–150 | Modified |

> **Scope note**: Unlike PR #82, this PR does **not** map to any screening-task PDF section. The screening tasks cover (1) repo setup, (2) Design Check tab, (3) Custom Load 2D visualization. PR #106 is a standalone platform feature: it adds **live, on-the-fly IRC 6 wind-load and temperature-load value computation** inside the *Additional Inputs* dialog for the plate-girder bridge workflow.

---

## 2. PR Summary (from the PR description)

- Added **IRC 6 Wind Load values** to the UI.
- Added **IRC 6 Temperature Load values** to the UI.
- Showing **only the two required Wind outputs**.
- Added **default values** for Average Exposed Height and Terrain Type.

---

## 3. The Event-Driven Compute Mechanism (context)

Neither file in this diff contains the dialog's event loop — this is a *schema + handler* change that plugs into an existing generic builder. The wiring that makes PR #106 work lives in the **UI builder**:

```
common_ui_builder.py:967-987  (TYPE_TEXTBOX / TYPE_COMBOBOX)
```

Flow when a field with `"on_change_compute"` is edited:

1. The field def declares `"on_change_compute": {"function": "<method_name>"}`.
2. The builder connects the widget's signal (`textChanged` for textboxes, `currentTextChanged` for comboboxes) to an internal `_trigger_compute(_val)` closure (lines 972–983).
3. `_trigger_compute` calls `getattr(_ai, _fn)(_ai.working_input_dict)` — i.e. it invokes the named compute method on the **dialog object** (`ai` = `AdditionalInputsWidget`), passing the dialog's current `working_input_dict`.
4. The compute method returns a `dict` mapping output `KEY_*` → formatted value string.
5. The builder walks that dict: for each `widget_id`, it does `root.findChild(QLineEdit, widget_id)` and `setText(str(value))` — writing the computed value into the read-only output field (lines 976–979).
6. Crucially, the function name is also appended to `ai._compute_functions` (line 986–987), so the same method is **re-run in batch at design time** (all registered computes executed together) rather than only on manual edit.

So PR #106 only has to:
- add the two compute methods to `AdditionalInputsWidget`, and
- annotate the input field schemas with `on_change_compute` + `default`.

---

## 4. File 1 — `ui_fields_additional_input.py` (schema change)

All changes are inside the Wind Load (`WL`) and Temperature Load (`TL`) tab schemas. The rows are restructured from single-line compact dicts into multi-line objects to add `"default"` and `"on_change_compute"` keys.

### 4.1 Wind Load (WL) Input rows — hunks at `@@ -805,9 +805,38 @@`

Three input rows get `on_change_compute` → `_compute_wind_values`:

| Field | `type` | `default` added | `read_only` | `on_change_compute` |
|-------|--------|-----------------|-------------|----------------------|
| `KEY_WL_BASIC_WIND_SPEED` (Basic Wind Speed, Vb m/s) | `TYPE_TEXTBOX` | — | `True` | `_compute_wind_values` |
| `KEY_SL_AVG_EXPOSED_HEIGHT` (Avg Exposed Height, H m) | `TYPE_TEXTBOX` | `"10"` | — | `_compute_wind_values` |
| `KEY_SL_TERRAIN_TYPE` (Type of Terrain) | `TYPE_COMBOBOX` | `"Plain Terrain"` | — | `_compute_wind_values` |

-  `Basic Wind Speed` stays read-only (auto-filled from project location).
-  2 defaults were added — `"10"` for height and `"Plain Terrain"` for the combo — per PR bullet 4.

### 4.2 Temperature Load (TL) Inputs — hunks at `@@ -861,8 +890,28 @@`

| Field | `type` | `enabled` | `read_only` | `on_change_compute` |
|-------|--------|-----------|-------------|----------------------|
| `KEY_TL_HIGHEST_MAX_TEMP` (Highest Max Air Temp °C) | `TYPE_TEXTBOX` | `False` | `True` | `_compute_temperature_values` |
| `KEY_TL_LOWEST_MIN_TEMP` (Lowest Min Air Temp °C) | `TYPE_TEXTBOX` | `False` | `True` | `_compute_temperature_values` |

Both are `placeholder: "From Project Location"` (auto-filled), disabled + read-only.

### 4.3 Output targets exist in the schema

The compute methods write into these read-only outputs, already defined in the schema (verified in checkout):

- Wind: `KEY_WL_HOURLY_MEAN_WIND` (Hourly Mean Wind Speed, Vz m/s), `KEY_WL_HOURLY_WIND_PRESSURE` (Hourly Wind Pressure, Pz N/m²).
- The extra wind-force outputs (FT, FL, FV, on live load etc.) are **commented out** (lines 868–873) — this matches PR description bullet 3 ("only the two required Wind outputs").
- Temperature: `KEY_TL_BRIDGE_TEMP_MIN/MAX` ("Minimum/Maximum °C") and `KEY_TL_TEMP_RISE/FALL`.

---

## 5. File 2 — `additional_inputs.py` (compute methods)

Two new methods added to `AdditionalInputsWidget`, inserted immediately after `_compute_seismic_values` (the `_compute_*` family), at hunk `@@ -191,6 +191,63 @@`.

Utility import is done **lazily / locally inside each method**:
`from osdagbridge.core.utils.codes.irc6_2017 import IRC6_2017`.
This avoids a hard module-level import and keeps the code alloc-only on compute.

### 5.1 `_compute_wind_values(self, working_diff_dict) -> dict`

```
Inputs read: KEY_WL_BASIC_WIND_SPEED, KEY_SL_AVG_EXPOSED_HEIGHT, KEY_SL_TERRAIN_TYPE
```

1. Guard — if any of the three is empty → return `{}` (no update).
2. Parse `height` and `basic_wind_speed` as `float` (case). On parse failure → `{}`.
3. Map UI terrain string → IRC token:
   ```
   "Plain Terrain"             -> "plain"
   "Terrain with Obstructions" -> "obstructed"
   (fallback default: "plain")
   ```
4. Call `IRC6_2017.table_12(height, static map clipped, basic_wind_speed)` → returns `result = {"Vz": .., "Pz": ..}`.
5. Return formatted output dict:
   ```python
   {
     KEY_W_SL_HOURLY_MEAN_WIND:   f"{result['Vz']:.2f}",   # Hourly wind speed Vz (m/s)
     KEY_W_SL_HOURLY_WIND_PRESSURE: f"{result['Pz']:.2f}", # Hourly wind pressure Pz (N/m²)
   }
   ```

**Underlying IRC computation — `IRC6_2017.table_12`** (verified in `core/utils/CODES/irc6_2017.py:558`):
- Base table of (Vz, Pz) for Vb = 33 m/s across heights, per terrain.
- Height ≤ 10 → use the 10 m row ("Up to 10 m" clause).
- Otherwise exact match, else linear interpolation between the bounding rows.
- Scale: Vz × `Vb/33`; Pz × `(Vb/33)²` per IRC 6 Cl. 209.2 (Clauses change this).

### 5.2 `_compute_heat_values / _compute_temperature_values(self, working_dict)` — em-dash guard

```python
Inputs:  KEY_TD_HIGHEST_MAX_TEMP, KEY_TD_LOWEST_MIN_TEMP
```

1. Guard — if either is empty **or equals the em-dash placeholder `"—"`** → return `{}`.
   - The `"—"` case matters: project-location temperature placeholders render an em dash, which would otherwise crash `float(...)`. This guard is the fix.
2. Parse both as float; on failure → `{}`.
3. Call:
   ```python
   res = IRC6_1.cl_215_2_effective_bridge_temperature(max_temp, min_temp, 'metal', False)
   ```
4. Extract `t_min = res['T_min']`, `t_max = res['T_max']`, then derive:
   - `mean_temp = (t_max + t_min) / 2.0`
   - `rise = t_max - mean_temp`
   - `fall = mean_temp - t_min`
5. Return formatted outputs:
   ```python
   {
     KEY_TD_BRIDGE_TEMP_MIN: f"{t_min:.2f}",
     KEY_TD_BRIDGE_TEMP_MAX: f"{t_max:.2f}",
     KEY_TD_TEMP_RISE:       f"{rise:.2f}",
     KEY_TD_TEMP_FALL:       f"{fall:.2f}",
   }
   ```

**Underlying IRC — `cl_215_2_effective_bridge_temperature`** (static, `irc6_2017.py:398`), called with `structural_type='metallic', snowbound=False`:
- Metallic, non-snowbound → `eff_min = T_min_shade − 10 FUs` and `eff_max = T_max_shade + 15 °C`.
- Snowbound → fixed `-35 °C to +50 °C`.
- Non-metallic (restrained) → Table 15: mean ± 10 (Δ>20) or ± 5 (Δ<20).

So the `rise`/`fall` derivation (step 4) matches the "Temperature for Design" section in the TL tab: Rise = Max EBT − Mean; Fall = Mean − Min EBT.

### 5.3 Incidental change

- The module docstring on line 1 had a **UTF-8 BOM** (`﻿"""`) removed → `"""` (hunk `@@ -1,4 +1,4 @@`). Cosmetic / encoding cleanup, no runtime behavior change.

---

## 6. Data Flow Diagram

```
   User edits field                 on_change_compute wired
   (text / combo)      ─────────────►  common_ui_builder._trigger_compute
                                         │  signature(_writing_dict)
                                         ▼
   dialog._compute_wind_values() / _compute_temperature_values()
         │  guard / default / float parse
         ├── IRC6_ IRC2017.table_2d (Vz, Pz)           [wind]
         └── IRC6_ IRC2017.cl_215_2 (T_min, T_max)     [temp]  → mean/rise/fall locally
         ▼
   returns { KEY: "formatted" }
         ▼
   builder: for each KEY → findChild(QLineEdit, KEY) → setText(value)   (read-only output)
         ▼
   output shown live; method ALSO recorded into _apply_f#/_compute_functions for batch run at design
```

---

## 7. Risks & Open Questions

1. **Host `read_only` + `enabled=False` + widget change signals**: the TL inputs are `enabled: False` (read-only, auto-filled). If `enabled=False` suppresses Qt signals, the `on_change_compute` for temperature may never fire on user action — it relies primarily on the **batch `_compute_functions` invocation at design time**. Confirm `_compute_*` batch is called in the dialog-build path.
2. **Height default "10" hard-coded**: default exposed height is `"10"` m, terrain defaults to `"Plain Terrain"`. These may not match an actual project location until the user edits.
3. **Em-dash placeholder assumption**: `"—"` check protects against crash, but it is a display-sentinel and could be locale/theme dependent elsewhere.
4. **Duplicated logic**: `_compute_*` recompute is parallel to logic already in `_generate_results_values_builder.py` (wind at lines 660 refs; temp at lines 900). Two sources of truth — risk of drift. This PR keeps them separate/drives the UI, the builder drives the report.
5. **Metallic assumption**: temperature call hard-codes `structural_type='metal', snowbound=False`; a change to material or location (snowbound) not handled at this dialog.
6. **No `if vb==0` early-return for wind** in this PR (none required in wind method — unlike PR #104's `add_single_step` zero-speed skip). Minor: a 0 wind speed simply produces boring computed value 0.

---

## 8. References (repo paths)

- `src/osdagbridge/core/bridge_types/plate_girder/ui_simple_additional_input.py` → `PLATE_GIRDER_WIND_TAB_SCHEMA` / `_TEMPERATURE_LOAD_TAB_SCHEMA`
- `src/osdagbridge/desktop/ui/dialogs/additional_ loading/additional_inputs.py` → `_compute_wind_values` (line ~), `_compute_temperature_values`
- `src/osdagbridge/desktop/ui/dialogs/additional_input/ui_builder/common_ui_builder.py:967–987` → on_change_compute wiring
- `src/osdagbridge/core/ Codes/irc6_2017.py` → `table_12` (line 558), `cl_215_2_effective_bridge_temperature` (line 939)