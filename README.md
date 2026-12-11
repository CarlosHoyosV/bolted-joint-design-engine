# `bolted-joint-design-engine` — Parametric Fastener Selection, CAD & FEA

**Author:** Carlos Hoyos (`@CarlosHoyosV`)  
**Unit System:** SI / **NOM-008-SE-2021** ($\text{mm}$, $\text{N}$, $\text{kN}$, $\text{MPa}$, $\text{GPa}$, $\text{N}\cdot\text{m}$, $\text{g}$)  
**Engineering Stack:** Python 3.11 · FreeCAD 26.3 (`Part`, `MeshPart`) · Gmsh (`C3D10`) · CalculiX (`ccx`) · Vector SVG & LaTeX/TikZ (`siunitx`, `booktabs`)

---

## Case Studies

| Case | Description | Verification Scope | Key Deliverables |
| :--- | :--- | :---: | :--- |
| **01** | [Axial Bolted Joint (Clamped Plates / Pillow Block)](./cases/01_axial_pillow_block/README.md) | **2 Levels** *(Analytical + Linear Elastic FEA)* | 46-candidate ISO matrix, SVG + TikZ/PDF diagrams, `.STEP`/`.DXF`/`.STL` |
