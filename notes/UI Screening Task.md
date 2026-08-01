## UI & Feature Development (Bridge Module)

## Introduction

This task evaluates your ability to:

- Work with an existing Osdag Bridge codebase

- Implement engineering design checks in UI

- Develop dynamic visualization (CAD-like UI)

- Follow proper UI architecture and Git workflow

## Objective

Extend the Osdag Bridge module by implementing the following features:

- Design Check calculations displayed in the UI (Task 2)

- Custom Load visualization in 2D CAD style (Task 3)

Your implementation must:

- Follow the existing UI layout and style conventions

- Use consistent fonts and spacing throughout

- Avoid unnecessary hardcoding of values

- Separate UI components from calculation logic

## Required Tasks

## 1. Setup Osdag Bridge (Mandatory) and Create a Draft PR on completion of Tasks 2 and 3

All candidates must complete this task before proceeding to Tasks 2 and 3. Set up the development environment and confirm the application runs correctly.


1.1. Repository Setup

Follow the steps below to set up the development environment:

a. Clone OsdagBridge Repository

git clone https://github.com/Nidhikhare12/OsdagBridge.git

cd OsdagBridge

git checkout screening-task-ui

b. Create Conda Environment

conda create -n osdagbridge-env python=3.12 -c conda-forge

conda activate osdagbridge-env

c. Install Dependencies

conda install -c conda-forge pyside6

conda install fiona shapely

d. Run the Application and verify it launches successfully

cd osdagbridge/src

python -m osdagbridge.desktop

1.2. Complete Tasks 2 and 3, then create a Draft PR on the Screening_tasks branch

1.3. Resolve any merge conflicts before submission

1.4. Maintain clean, descriptive commit messages throughout

- 2. Design Check Tab Implementation

In the Output dock, locate the Steel Design dialog box within the Design Check tab. Several empty boxes within the Design Check tab are currently present — your task is to populate each with the relevant equation and computed result.

## Path to Output Dock:


OsdagBridge\src\osdagbridge\desktop\ui\docks\output_dock.py

## Path to Steel Design dialog box:

OsdagBridge\src\osdagbridge\desktop\ui\dialogs\steel_design.py


- 2.1. Required Checks & Equations

Implement all of the following equations in the UI of Design Check tab:

- 1. Strength Limit State (Flexure)

## Where:

M, flexural resistance

plastic section modulus

fy yield strength

factored bending moment (Demand)

- 2. Strength Limit State (Shear)


Where:

A, shear area

3. Interaction (Bending + Shear)

- 4. Lateral Torsional Buckling (LTB)


Critical moment:

Simplified (acceptable for task):

Where:

E = Young's modulus

1, = minor axis inertia

G = shear modulus

J = torsional constant

= unbraced length

- 5. Resistance to Longitudinal and Transverse Shear

Where:

= shear resistance of concrete

= shear resistance of reinforcement

- 6. Fatigue Check


Where:

fatigue strength (detail category)

7. Stress Limitation

Where:

Z, elastic section modulus

- 8. Deflection and Crack Control

(Default z

## 2.2. UI Requirements

Each design check box must display equation for capacity (formatted text or LaTeX-style rendering)

Focus is on UI integration and logical wiring, not backend completeness.

## 3. Custom Load Visualization (2D CAD)

Navigate to Additional Inputs → Loading → Custom Load tab. You will implement a dynamic 2D CAD visualization that renders different load types based on user input.


Path to custom_load_tab.py :

OsdagBridge\src\osdagbridge\desktop\ui\dialogs\tabs\sub_tabs\loading\custom_load_tab.py

## 3.1 Objective

Create a dynamic 2D CAD visualization for the following three custom load types. Each diagram must show the bridge deck, girder(s), the load symbol, and its position.

- Point load: A single downward arrow positioned at the user-specified location along the span.

*Point load — single arrow at position x on the deck*

- Line load: A series of evenly spaced downward arrows with a connecting horizontal line, spanning from x₁ to x₂ as specified by the user.


*Line load — uniform distributed load from x₁ to x₂*

- Area load: A shaded rectangular region with distributed arrows covering the loaded area, defined by the user-specified start and end coordinates.

*Area load — shaded region over the loaded deck area*

## 3.2 Views Required

Implement the following views:

- Cross-Section View — shows the deck, girders, and load acting on the section (similar to the figures shown above)

- Elevation View — shows the load position along the span length (optional; bonus will be added)

- 3D visualization using OpenGL or an equivalent external library (optional; bonus will be added)

## 3.3 Implementation Notes

- Use PySide6 widgets: QGraphicsView or QPainter

- Ensure scale consistency across views


- Use clear labels for load magnitude, position, and direction

- Visualization must update dynamically when load type or position values change

## Submission Requirements

- Link 1: Video Demonstration

- Create a short video showcasing the functionality of your code. A simple screengrab is sufficient; no need for curation. The video can be silent. Upload it as an unlisted video on YouTube. Provide the link.

- Link 2: GitHub Repository Link

- Provide the GitHub repository link and add osdag-admin as a collaborator. [URL 🔗](https://github.com/osdag-admin)

- Report: Documentation

- Submit a PDF document explaining the code you have created.

- ZIP File

- Submit a ZIP file containing all relevant files and codes for the project.

- Pull Request (Mandatory for Evaluation)

You must raise a Pull Request to the repository: https://github.com/Nidhikhare12/OsdagBridge.git targeting the branch screening-task-ui.

- Only make changes in the intended files.

- Ensure there are no merge conflicts.

- Submissions without a PR will not be evaluated.

Note: The deliverables listed are minimum requirements. Please modify/enhance as you feel best.
