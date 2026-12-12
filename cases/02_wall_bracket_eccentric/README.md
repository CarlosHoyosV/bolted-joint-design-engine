# Case Study 02: Eccentric Wall-Mounted 3-Bolt Bracket

**Unit System:** SI / **NOM-008-SE-2021** ($\text{mm}$, $\text{N}$, $\text{kN}$, $\text{MPa}$, $\text{GPa}$, $\text{N}\cdot\text{m}$, $\text{kg}$)  
**Methodological References:** *Juvinall & Marshek (2013), Ch. 10 (Friction-Shear & Eccentric-Shear Benchmarks)* · *ISO 261/262, ISO 898-1, ISO 4014, ISO 4032, ISO 7089*.

---

## 1. Design Specification

A cantilevered structural wall bracket ($L = 500\text{ mm}$) is mounted to a rigid wall via a triangular **3-bolt ISO group** at $E(0, 100)\text{ mm}$, $D_L(-150, 400)\text{ mm}$, and $D_R(+150, 400)\text{ mm}$, pivoting about the bottom edge $A$ ($y = 0\text{ mm}$). It supports a vertical service load $P = 24.0\text{ kN}$ ($n_d = 6.0 \rightarrow$ design overload $P_{\text{ov}} = 144.0\text{ kN}$) applied with lateral eccentricity $e_x = +150\text{ mm}$ relative to the bolt-group centroid $O(0, 300)\text{ mm}$.

---

## 2. Vector Technical Diagrams (`.svg`)

| Free-Body Elevation (Mode A: Pivot & Tension) | Eccentric Shear Vector Diagram (Mode B) |
| :---: | :---: |
| ![Bracket FBD](./outputs/bracket_fbd_section.svg) | ![Eccentric Shear Vectors](./outputs/eccentric_shear_vectors.svg) |

---

## 3. Comparative Fastener Selection (*Mode A vs. Mode B*)

| Analytical Regime (Overload $P_{\text{ov}} = 144\text{ kN}$, $S_p = 650\text{ MPa}$) | Key Analytical Metrics | Optimal ISO Fastener |
| :--- | :--- | :--- |
| **Mode A (Friction-carried shear, $\mu = 0.40$)** | $F_D = 87.27\text{ kN}$, $F_E = 21.82\text{ kN}$, $A_{t,\text{req}} = 134.27\text{ mm}^2$, $F_{\text{fric}} = 67.35\text{ kN} > 24\text{ kN}$ | **M16 × 2.0 — Class 9.8** ($A_t = 157.0\text{ mm}^2$) |
| **Mode B (Neglecting friction — Tension + Eccentric Shear Von Mises)** | $r_D = 180.28\text{ mm}$, $F''_D = 37.09\text{ kN}$, $V_{D_R} = 81.50\text{ kN}$, $F_{\text{eq}} = 165.96\text{ kN}$, $d_{\text{req}} = 18.03\text{ mm}$ | **M20 × 2.5 — Class 8.8** *(or M16 Class 10.9)* |

Full comparative tables: [`selection_table.md`](./outputs/selection_table.md) · [`selection_table.tex`](./outputs/selection_table.tex) *(SI / NOM-008-SE-2021 `booktabs` + `siunitx`)*.

---

## 4. 3-Level Verification (Service Load $P = 24\text{ kN}$, M20 Class 8.8 Bolts)

| Metric | 1. Analytical (Mode A / Mode B) | 2. Linear Elastic FEA (`C3D10`) | 3A. Contact FEA $\mu = 0.40$ *(Friction)* | 3B. Contact FEA $\mu = 0.01$ *(Slip)* |
| :--- | :---: | :---: | :---: | :---: |
| **Critical bolt** | **$D_R$** | **$D_R$** | **$D_R$** | **$D_R$** |
| **Total preload (3 bolts)** | $242.55\text{ kN}$ *(0.55 $S_p A_t$)* | *Not included* | **242.54 kN** *($\Delta T=-177.2\,^\circ\text{C}$)* | **242.54 kN** *($\Delta T=-178.8\,^\circ\text{C}$)* |
| **Wall normal clamping** | — | — | **243.02 kN** | **244.15 kN** |
| **Bracket tip deflection** | *Rigid bracket* | **0.524 mm** | **0.408 mm** | **0.505 mm** *(+23.8 % from slip)* |
| **Mean VM in $D_R$** | $26.1\text{ MPa}$ *(no $F_i$)* | **106.93 MPa** *(no $F_i$)* | **230.52 MPa** *(with $F_i$)* | **251.21 MPa** *(+9.0 % from shear)* |
| **Peak VM in $D_R$** | — | **194.86 MPa** | **355.34 MPa** | **393.41 MPa** *(+10.7 % from shear)* |
| **Mean VM in $D_L$** | $23.2\text{ MPa}$ *(no $F_i$)* | **29.30 MPa** | **227.66 MPa** | **228.99 MPa** |
| **Mean VM in $E$** | $19.6\text{ MPa}$ *(no $F_i$)* | **78.25 MPa** | **220.25 MPa** | **234.33 MPa** *(+6.4 % from shear)* |

---

## 5. Engineering Conclusions & Practical Takeaways

1. **Design & Selection Criterion (Mode A vs. Mode B):**
   * If clean dry-metal friction ($\mu \ge 0.40$) and retained preload ($0.55 S_p A_t$) are strictly controlled, **3× M16 × 2.0 Class 9.8** bolts are sufficient ($F_{\text{fric}} = 67.35\text{ kN} > 24.0\text{ kN}$).
   * In industrial service subject to vibration, accidental lubrication, or preload relaxation, eccentric shear transfers directly to the bolt shanks; the upper-right bolt **$D_R$** governs ($V_{D_R} = 81.50\text{ kN}$, $F_{\text{eq}} = 165.96\text{ kN}$, $d_{\text{req}} = 18.03\text{ mm}$), making **3× M20 × 2.5 Class 8.8** with the unthreaded shank at the shear plane ($z = 0$) the robust choice.
2. **Quantifying Friction Loss via 3-Level FEA:** Every modeling level confirms **$D_R$** as critical due to constructive addition of primary direct shear ($F'_y$) and torsional shear ($F''_D$). Dropping friction from $\mu = 0.40$ (Level 3A) to $\mu = 0.01$ (Level 3B) increases bracket tip deflection by **+23.8%** ($0.408 \to 0.505\text{ mm}$) and peak von Mises stress in $D_R$ by **+10.7%** ($355.34 \to 393.41\text{ MPa}$).
3. **Structural Geometry & Wrench Access:** Placing the horizontal flange at the **top** ($y = 460\text{–}484\text{ mm}$) with **outer diagonal gussets** ($x = \pm 200\text{..}220\text{ mm}$) sloping to pivot $A$ ($y = 0$) cuts tip deflection by **38%** while keeping all 3 bolt heads unobstructed for torque-wrench access.

---

## 6. 3D CAD Deliverables & Telemetry

* [`wall_bracket_assembly.FCStd`](./outputs/wall_bracket_assembly.FCStd) — Native parametric FreeCAD 26.3 assembly (11 solids, $163.48\text{ kg}$)
* [`wall_bracket_assembly.step`](./outputs/wall_bracket_assembly.step) — Neutral ISO 10303-21 STEP solid
* [`wall_bracket_assembly.dxf`](./outputs/wall_bracket_assembly.dxf) — 2D CAD exchange drawing
* [`wall_bracket_assembly.stl`](./outputs/wall_bracket_assembly.stl) — 3D tessellated mesh (2,508 facets)
* [`metrics.json`](./outputs/metrics.json) · [`fea_metrics.json`](./outputs/fea_metrics.json)

---

<details>
<summary>Resumen en Español (Caso de Estudio 02)</summary>

<br>

Ménsula estructural en voladizo ($L = 500\text{ mm}$) fijada a muro mediante grupo triangular de **3 pernos ISO** en $E(0, 100)$, $D_L(-150, 400)$ y $D_R(+150, 400)\text{ mm}$ bajo carga de servicio $P = 24.0\text{ kN}$ ($n_d = 6.0$, sobrecarga $144\text{ kN}$) con excentricidad lateral $e_x = +150\text{ mm}$.

* **Selección comparativa:** **Modo A (fricción $\mu=0.40$)** $\rightarrow$ **M16 × 2.0 Clase 9.8** ($F_{\text{fric}} = 67.35\text{ kN} > 24\text{ kN}$); **Modo B (sin fricción, tensión + cortante excéntrico Von Mises)** $\rightarrow$ $d_{\text{req}} = 18.03\text{ mm}$ $\rightarrow$ **M20 × 2.5 Clase 8.8** con vástago liso en el plano de corte.
* **FEA de 3 Niveles:** Todos los niveles identifican a **$D_R$** como perno crítico; perder fricción ($\mu = 0.40 \to 0.01$) incrementa la deflexión en punta en **+23.8 %** ($0.408 \to 0.505\text{ mm}$) y el esfuerzo Von Mises pico en $D_R$ en **+10.7 %** ($355.34 \to 393.41\text{ MPa}$).

</details>
