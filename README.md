# `bolted-joint-design-engine` — Parametric Fastener Selection, CAD & 3-Level FEA

**Author:** Carlos Hoyos (`@CarlosHoyosV`)  
**Unit System:** SI / **NOM-008-SE-2021** ($\text{mm}$, $\text{N}$, $\text{kN}$, $\text{MPa}$, $\text{GPa}$, $\text{N}\cdot\text{m}$, $\text{g}$)  
**Engineering Stack:** Python 3.11 · FreeCAD 26.3 (`Part`, `MeshPart`) · Gmsh (`C3D10`) · CalculiX (`ccx`) · Vector SVG & LaTeX/TikZ (`siunitx`, `booktabs`)

---

## Overview

Deterministic Python engineering pipeline for **bolted-joint analytical sizing**, **comparative ISO fastener selection** (*why one bolt passes and why others are rejected*), **original vector technical diagrams** (SVG + LaTeX/TikZ PDF using a CIELAB-verified *Industrial Slate & Steel Blue* palette), **parametric 3D CAD exports** (`.FCStd`, `.STEP`, `.DXF`, `.STL`), and **multi-level Finite Element verification** in CalculiX (`ccx`).

All dimensional and mechanical properties are sourced from public engineering standards (**ISO 261/262**, **ISO 898-1**, **ISO 4014**, **ISO 4032**, **ISO 7089**). Academic references (*Juvinall & Marshek, 2013*; *Budynas & Nisbett, 2020*) are cited strictly as numerical validation benchmarks.

---

## Case Studies

| Case | Description | Verification Scope | Key Deliverables |
| :--- | :--- | :---: | :--- |
| **01** | [Axial Bolted Joint (Clamped Plates / Pillow Block)](./cases/01_axial_pillow_block/README.md) | **3 Levels** *(Analytical + Linear Elastic FEA + Nonlinear Contact & Preload)* | 46-candidate ISO matrix, SVG + TikZ/PDF diagrams, `.STEP`/`.DXF`/`.STL`, $F_b/F_m$ separation curve |
| **02** | [Eccentric Wall-Mounted 3-Bolt Bracket](./cases/02_wall_bracket_eccentric/README.md) | **3 Levels** *(Friction Mode A vs. Eccentric Shear Mode B + Contact $\mu=0.40$ vs. $0.01$)* | FBD & shear-vector SVGs, `siunitx` table, `.STEP`/`.DXF`/`.STL`, friction-vs-slip FEA comparison |
| **03** | [Fatigue-Loaded Pressure-Cylinder Flange](./cases/03_fatigue_pressure_flange/README.md) | **3 Levels** *(Goodman/Gerber/ASME/Langer + Metal-to-Metal vs. Soft Gasket Contact FEA)* | Haigh, flange section & $K_i$ sweep SVGs, `siunitx` table, 34-solid `.STEP`/`.DXF`/`.STL`, gasket collapse FEA |

---

## Quick Local Execution

```powershell
# 1. Analytical solver, ISO comparative selector, and SVG/TikZ diagrams
python cases/01_axial_pillow_block/run_case_01.py
python cases/02_wall_bracket_eccentric/run_case_02.py
python cases/03_fatigue_pressure_flange/run_case_03.py

# 2. Parametric 3D CAD (.FCStd, .STEP, .DXF, .STL) + CalculiX FEA
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/01_axial_pillow_block/build_cad_and_fea.py
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/01_axial_pillow_block/run_nonlinear_contact_fea.py
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/02_wall_bracket_eccentric/build_cad_and_fea.py
& "C:\Program Files\FreeCAD 26.3\bin\python.exe" cases/03_fatigue_pressure_flange/build_cad_and_fea.py

# 3. Benchmark & CIELAB palette unit tests
python -m unittest discover -s tests -v
```

---

<details>
<summary>Resumen en Español (Motor de Diseño y Selección de Uniones Atornilladas)</summary>

<br>

Herramienta determinista en **Python 3.11 + FreeCAD 26.3 + CalculiX (`ccx`)** para el dimensionamiento analítico, selección comparativa normalizada (**ISO 261/262**, **ISO 898-1**, **ISO 4014/4032/7089** bajo sistema **SI / NOM-008-SE-2021**), generación de diagramas vectoriales originales (**SVG + LaTeX/TikZ**) con paleta de alto contraste CIELAB, modelado CAD 3D (`.STEP`, `.DXF`, `.STL`) y validación FEA de 3 niveles (Analítico, FEA Estático Lineal y FEA No Lineal por Contacto y Precarga).

* **Caso 01:** Unión axial en placas sujetas con $2\times$ pernos **M10 × 1.5 × 50 mm Clase 5.8** ($k_b$ y $k_m$ validados frente a FEA elástico y curva de separación no lineal hasta $27\text{ kN}$).
* **Caso 02:** Ménsula excéntrica a muro con grupo de 3 pernos (**Modo A fricción M16 Clase 9.8** vs. **Modo B cortante excéntrico M20 Clase 8.8**) comparando contacto con fricción ($\mu=0.40$) frente a deslizamiento ($\mu=0.01$).
* **Caso 03:** Brida circular multimaterial (tapa AISI 1020 + cilindro hierro gris ASTM A48 G25) bajo fatiga cíclica ($0\text{–}10\text{ MPa}$, **8× M12 × 1.75 × 60 mm Clase 8.8**), evaluando Goodman, Gerber, ASME-Elíptico y Langer frente a colapso de rigidez por empaque blando.

</details>
