# Chapter 2 Context: Screening Task (Osdag Bridge UI & Feature Development)

## Overview & Scope
The Screening Task evaluated the ability to extend the existing Osdag Bridge application (`OsdagBridge` repository) by implementing engineering design checks in the UI and creating dynamic 2D and 3D load visualizations.

The screening task comprises three core feature developments in exact order:
1. **Design Check Tab Implementation** (Written description + IS 800/IRC equations + UI screenshot)
2. **2D Custom Load CAD Visualization** (Written description + UI screenshot + Full Python Code listing of `custom_load_canvas.py` + Code explanation)
3. **3D OpenGL Load & Geometry Visualization** (Written description + UI screenshot)

---

## Deliverables & Assets Mapping

### 1. Figures / Diagrams (`figures/`)
- `figures/Design_check.png`: Screenshot of the populated Steel Design Check tab showing equations, DCR values, and status badges.
- `figures/2d_custom_load.png`: Screenshot of the 2D CAD canvas displaying dynamic point, line, and area load diagrams.
- `figures/3d_view_implementation.png`: Screenshot of the 3D OpenGL bridge scene showing slabs, girders, and 3D load vectors.

### 2. Code Files (`codes/`)
- `codes/custom_load_canvas.py`: Primary NEW Python script implementing the `QGraphicsView`-based 2D CAD canvas for Point, Line, and Area loads. Embedded in full in the LaTeX report using line numbers (`numbers=left`).
- `codes/custom_load_tab.py`: Existing modified tab container file. Changes documented in narrative text (UI wiring, debouncing, 2D/3D toggle, magnitude validator).

---

## Technical Content Guidelines

- **Focus on Technical Substance**: Keep text clean, technical, and grounded in engineering math and code structure. Omit repetitive buzzwords, hex color codes, and arbitrary pixel measurements.
- **Primary Code Listing (`custom_load_canvas.py`)**: Included via `\lstinputlisting[language=Python, caption={2D CAD Custom Load Canvas Implementation (custom\_load\_canvas.py)}, label={lst:custom_load_canvas}, numbers=left]{codes/custom_load_canvas.py}`.
- **Narrative Coverage for Container (`custom_load_tab.py`)**:
  - Horizontal `QSplitter` layout separating diagram/input controls from the help panel.
  - View toggle button group (`QButtonGroup`) for switching between Cross-Section and Elevation views.
  - Debounced input handling using a 100ms `QTimer.singleShot` to prevent redraw lag while typing.
  - Magnitude validation with dynamic unit labels (`kN`, `kN/m`, `kN/m²`).
  - Saved-loads data table (`QTableWidget`) tracking load case, type, magnitude, and positioning metrics.
  - PNG diagram export functionality utilizing `canvas.grab()` and native file dialogs.

---

## Detailed Task Breakdown & Section Structure

### Section 2.1: Problem Statement
*(Drawn directly from `UI Screening Task.pdf` official documentation and reference reports)*

The screening task aimed to extend the Osdag Bridge module by implementing key engineering UI features and dynamic visualizations:
- **Design Check Calculations in UI**: Populate empty check cards in the Steel Design dialog box (`Design Check` tab inside `Output Dock`) with relevant capacity equations, computed results, demand-capacity ratios (DCR), and visual status indicators following IS 800:2007 and IRC standards.
- **Custom Load Visualization in 2D CAD Style**: Create a dynamic 2D CAD canvas under `Additional Inputs -> Loading -> Custom Load` to render point, line, and area loads dynamically based on user input.
- **3D OpenGL Visualization**: Develop a 3D visual scene rendering concrete slabs, girders, and load vectors with fallback handling for hardware compatibility.

All implementations were required to adhere to existing UI layout conventions, maintain consistent typography and spacing, avoid hardcoded values, and separate UI components from calculation logic.

---

### Section 2.2: Design Check Tab Implementation
- **Location**: Output Dock -> Steel Design Dialog -> `Design Check` Tab.
- **Calculation Logic**: Pure calculation routines separated into `design_checks.py` for 8 structural checks (Flexure, Shear, Interaction, LTB, Longitudinal & Transverse Shear, Fatigue, Stress Limitation, Deflection).
- **UI Components & Features**:
  - Rendered RichText HTML equations for each capacity check.
  - DCR (Demand-Capacity Ratio) labels ($DCR = \text{Demand} / \text{Capacity}$).
  - Custom `StatusBadge` widget (PASS / FAIL / Neutral states).
  - Custom `UtilizationBar` progress bar widget indicating DCR capacity status.
  - Aggregate summary bar for total pass/fail counts.
  - Live data pipeline wired with `Qt.UniqueConnection` to prevent duplicate signal triggers on dialog reloads.
- **Figure**: `figures/Design_check.png` *(No code listing)*

---

### Section 2.3: 2D Custom Load CAD Visualization
- **Location**: Additional Inputs -> Loading -> Custom Load Tab (2D View toggle).
- **Canvas Implementation (`custom_load_canvas.py`)**: Built using PySide6 `QGraphicsView` and `QGraphicsScene`.
  - Scalable coordinate mapping converting physical bridge dimensions (meters) to canvas space.
  - Automatic `fitInView(KeepAspectRatio)` zoom scaling on view mode switches and geometry updates.
- **Tab Container Modifications (`custom_load_tab.py`)**:
  - Replaced static placeholder frame with a horizontal `QSplitter` layout.
  - Added exclusive `QButtonGroup` view toggles (`btn_cross_section` / `btn_elevation`).
  - Added debounced input fields (100ms `QTimer.singleShot`) connecting load inputs to canvas redraw slots.
  - Added magnitude input validation with dynamic unit label switching (`kN`, `kN/m`, `kN/m²`).
  - Added 5-column saved-loads `QTableWidget` including magnitude with unit formatting.
  - Added PNG diagram exporter utilizing `canvas.grab()` and `QFileDialog`.
- **Supported Load Types**:
  - **Point Load**: Single downward arrow at user-specified $x$ coordinate with dimension lines from left edge and magnitude label (`P = <val> kN`).
  - **Line Load**: Series of evenly spaced downward arrows connected by a horizontal distribution line spanning $x_1 \to x_2$, with magnitude label (`w = <val> kN/m`).
  - **Area Load**: Translucent rectangular region with distributed downward load arrows covering loaded span $x_1 \to x_2$, with magnitude label (`q = <val> kN/m²`).
- **Views**:
  - **Cross-Section View**: Renders deck thickness, transverse girders (`G1`, `G2`, `G3`), and section load positions.
  - **Elevation View**: Renders deck profile and end support pylons along longitudinal span.
- **Figure**: `figures/2d_custom_load.png`
- **Code Listing**: Full `custom_load_canvas.py` code listing with line numbers (`numbers=left`) and detailed code explanation.

---

### Section 2.4: 3D OpenGL Load & Geometry Visualization
- **Location**: Additional Inputs -> Loading -> Custom Load Tab (3D View toggle).
- **Implementation Details**:
  - Built using `pyqtgraph.opengl` and NumPy array geometry.
  - Renders 3D concrete deck slabs, longitudinal girders, and 3D load vectors in real time.
  - Includes a 3-strike failure tolerance mechanism to gracefully degrade to a fallback message if hardware OpenGL drivers are unavailable.
- **Figure**: `figures/3d_view_implementation.png` *(No code listing)*

---

## Strict Rules Followed
1. **No PR Numbers**: PR numbers (#14, #82, etc.) and PR URLs are completely omitted.
2. **Correct Task Order**:
   - 2.1 Problem Statement
   - 2.2 Design Check Tab Implementation
   - 2.3 2D Custom Load CAD Visualization (2D is 2nd!)
   - 2.4 3D OpenGL Load & Geometry Visualization (3D is 3rd!)
3. **No Repetitive Buzzwords**: Speak naturally. Omit repetitive jargon like "architecture", hex color codes, or pixel measurements.
4. **Code Presentation**: Full `custom_load_canvas.py` code listing with line numbers (`numbers=left`); narrative explanation for `custom_load_tab.py` modifications.
5. **Reference Alignment**: Structure strictly aligned with `ANUSHKA_BAJPAI_FOSSEE_REPORT`, `fossee_report.tex`, `notes/ref.pdf`, and `notes/CHAPTER-2/UI Screening Task.pdf`.
6. **Main LaTeX Files Untouched**: `fossee_report.tex` and `chapters/screening_task.tex` remain unaltered until explicitly directed.