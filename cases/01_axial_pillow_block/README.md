# Case Study 01: Axial-Loaded Bolted Joint (Clamped Plates / Pillow Block)

**Unit System:** SI / **NOM-008-SE-2021** ($\text{mm}$, $\text{N}$, $\text{kN}$, $\text{MPa}$, $\text{GPa}$, $\text{N}\cdot\text{m}$, $\text{g}$)  
**Methodological References:** *Juvinall & Marshek (2013), Ch. 10 (Static Overload & Preload Benchmark)* · *Budynas & Nisbett / Shigley (2020), Ch. 8 (Bolt Stiffness & $30^\circ$ Rotscher Pressure Cones)* · *ISO 261/262, ISO 898-1, ISO 4014, ISO 4032, ISO 7089*.

---

## 1. Design Specification

Two **AISI 1020** steel plates ($E = 207\text{ GPa}$, $t_1 = t_2 = 16\text{ mm}$) plus two **ISO 7089** plain washers ($t_w = 2.0\text{ mm}$, total grip $l = 36.0\text{ mm}$) clamp a housing subjected to a total static separating load $P_{\text{total}} = 9.0\text{ kN}$ shared equally across $N = 2$ through-bolts ($P = 4.5\text{ kN/bolt}$), with a design factor $n_d = 4.0$ ($18.0\text{ kN/bolt}$ overload), preload ratio $K_i = 0.90$, and nut-factor $K = 0.20$.

---

## 2. Vector Technical Diagrams (SVG + LaTeX/TikZ PDF)

| Parametric Sectioned View | Rotscher Pressure-Cone Model ($\alpha = 30^\circ$) |
| :---: | :---: |
| ![Sectioned View](./outputs/section_view.svg) | ![Pressure Cone](./outputs/pressure_cone.svg) |
| [LaTeX TikZ](./outputs/section_view.tex) · [Vector PDF](./outputs/section_view.pdf) | [LaTeX TikZ](./outputs/pressure_cone.tex) · [Vector PDF](./outputs/pressure_cone.pdf) |

---

## 3. Comparative Fastener Selection (*Why Selected vs. Rejected*)

The selector evaluated **46 standardized candidates** (**M6–M24** ISO 261/262 × **Property Classes 4.6, 5.8, 8.8, 9.8, 10.9, 12.9** ISO 898-1): **38 passed** and **8 were rejected**.

* **Optimal Recommended Fastener (Economical Static Class):** **M10 × 1.5 × 50 mm — ISO Class 5.8** ($A_t = 58.0\text{ mm}^2 \ge A_{t,\text{req}} = 47.37\text{ mm}^2$, $F_i = 19.84\text{ kN}$, $T = 39.67\text{ N}\cdot\text{m}$, $n_{\text{stat}} = 4.90$, $n_p = 1.07$, $n_0 = 5.39$).
* **Why smaller diameters in Class 5.8 are rejected:** **M6 × 1.0** ($A_t = 20.1\text{ mm}^2$, $n_{\text{stat}} = 1.70$) and **M8 × 1.25** ($A_t = 36.6\text{ mm}^2$, $n_{\text{stat}} = 3.09$) fail the proof-strength check under the $4\times$ design overload ($18.0\text{ kN}$).
* **Compact vs. over-specified alternatives:** **M8 × 1.25 Class 8.8** passes ($n_{\text{stat}} = 4.88$) with lower mass but requires quenched-and-tempered alloy steel at higher unit cost; diameters $\ge\text{M12}$ or Classes $8.8\text{–}12.9$ at $\ge\text{M10}$ add unnecessary mass or cost for static service.

Full comparative tables: [`selection_table.md`](./outputs/selection_table.md) · [`selection_table.tex`](./outputs/selection_table.tex) *(SI / NOM-008-SE-2021 `booktabs` + `siunitx`)*.

---

## 4. 3-Level Verification: Analytical vs. Linear Elastic FEA vs. Nonlinear Contact FEA

| Parameter (SI / NOM-008-SE-2021) | 1. Analytical (Shigley / Juvinall) | 2. Linear Elastic FEA (`C3D10`) | 3. Nonlinear Contact + Preload FEA (`C3D10`) | Modeling Notes |
| :--- | :---: | :---: | :---: | :--- |
| **Bolt stiffness $k_b$** | 403.923 MN/m | 394.320 MN/m *(-2.38 %)* | Implicit in 3D assembly | Stepped shank ($d=10$, $d_{t,\text{eq}}=8.594\text{ mm}$) |
| **Member stiffness $k_m$** | 1,813.239 MN/m *(Rotscher $30^\circ$)* | 1,633.193 MN/m *(-9.93 %)* | `SURFACE TO SURFACE` contact | $60\times60\text{ mm}$ plates, $\varnothing 11\text{ mm}$ bore, $\mu=0.15$ |
| **Initial preload $F_i$ ($P=0$)** | **19,836.0 N** | *Not included* | **19,837.3 N** *(+0.01 %)* | Calibrated thermal contraction ($\Delta T = -243.79\,^\circ\text{C}$) |
| **Effective stiffness factor $C$** | **0.18218** | **0.19448** *(+6.75 %)* | **0.01111** *(at $4.5\text{ kN}$)* | Distributed plate loading ($r \ge 10.5\text{ mm}$) lowers $C$ (VDI 2230 loading-plane effect) |
| **Bolt load $F_b$ ($P=4.5\text{ kN}$)** | **20,655.8 N** | *Only $P$: 4,500 N* | **19,887.3 N** | Preload shields the bolt from service load fluctuation |
| **Clamping force $F_m$ ($P=4.5\text{ kN}$)** | **16,155.8 N** | — | **15,387.3 N** | Integrated normal contact force at $z = 18\text{ mm}$ |
| **Thread stress (preload $P=0$)** | **342.00 MPa** | — | **346.07 MPa** *(+1.19 %)* | Equivalent tensile area away from fillet |
| **Thread stress ($P=4.5\text{ kN}$)** | **356.13 MPa** *(with $F_i$)* | **76.93 MPa** *(no $F_i$)* | **346.93 MPa** *(with $F_i$)* | Remains well below $S_p = 380\text{ MPa}$ |
| **Thread stress ($P=18\text{ kN}$, $4\times$)** | **310.34 MPa** *(no $F_i$)* | **307.72 MPa** *(no $F_i$)* | **357.16 MPa** *(with $F_i$)* | Still below $S_p = 380\text{ MPa}$ at $4\times$ overload |
| **Joint separation ($F_m \to 0$)** | $P_{\text{sep}} = 24.25\text{ kN}$ | — | $P \approx 22.5\text{ kN}$ ($F_m = 70.1\text{ N}$) | At $27\text{ kN}$: $F_m = 6.1\text{ N}$, $F_b = 27.01\text{ kN}$ |

### Joint Force vs. External Load Curve

![Joint Force vs External Load](./outputs/joint_load_curve.svg)

---

## 5. Engineering Conclusions & Practical Takeaways

1. **Final BOM Specification:** For a $9.0\text{ kN}$ static axial load across $2$ bolts ($4.5\text{ kN/bolt}$, $n_d = 4.0$), the optimal economical specification is **2× ISO 4014 M10 × 1.5 × 50 mm Class 5.8** hex bolts with ISO 7089 washers and ISO 4032 nuts, tightened to **$39.67\text{ N}\cdot\text{m}$** ($F_i = 19.84\text{ kN}$).
2. **Value of Each Modeling Level:** **Level 1 (Analytical)** and **Level 2 (Linear Elastic FEA)** agree within **-2.38%** on $k_b$ and **-9.93%** on $30^\circ$ Rotscher $k_m$, whereas **Level 3 (Nonlinear Contact + Preload FEA)** captures the true assembly stress ($346.07\text{ MPa}$), demonstrates the loading-plane shielding effect ($C_{\text{nl}} = 0.0111$), and keeps the bolt below proof strength ($357.16 < 380\text{ MPa}$) even at $4\times$ overload.
3. **Separation Margin:** Positive clamping force is preserved up to $P \approx 22.5\text{ kN/bolt}$ ($5\times$ service load), beyond which the plates separate ($F_m \to 0$) and the bolt carries $100\%$ of the external load ($F_b \to P$).

---

## 6. 3D CAD Deliverables & Telemetry

* [`pillow_block_joint.FCStd`](./outputs/pillow_block_joint.FCStd) — Native parametric FreeCAD 26.3 assembly (10 solids, $2.023\text{ kg}$)
* [`pillow_block_joint.step`](./outputs/pillow_block_joint.step) — Neutral ISO 10303-21 STEP solid
* [`pillow_block_joint.dxf`](./outputs/pillow_block_joint.dxf) — 2D CAD exchange drawing
* [`pillow_block_joint.stl`](./outputs/pillow_block_joint.stl) — 3D tessellated mesh (3,152 facets)
* [`metrics.json`](./outputs/metrics.json) · [`fea_metrics.json`](./outputs/fea_metrics.json) · [`fea_nonlinear_metrics.json`](./outputs/fea_nonlinear_metrics.json)

---

<details>
<summary>Resumen en Español (Caso de Estudio 01)</summary>

<br>

Diseño y verificación en **3 niveles** bajo unidades **SI / NOM-008-SE-2021** de una unión axial de dos placas de acero AISI 1020 ($16\text{ mm}$ c/u + arandelas ISO 7089 de $2\text{ mm}$, agarre $l = 36\text{ mm}$) sometida a $9.0\text{ kN}$ en $2$ pernos ($4.5\text{ kN/perno}$, $n_d = 4.0$).

* **Selección óptima:** **2× M10 × 1.5 × 50 mm Clase 5.8** ($F_i = 19.84\text{ kN}$, $T = 39.67\text{ N}\cdot\text{m}$, $n_0 = 5.39$); **M6** y **M8 Clase 5.8** se descartan por fluencia de prueba ante sobrecarga $4\times$.
* **Correlación Analítico vs. FEA:** El FEA elástico coincide en $-2.38\%$ para $k_b$ y $-9.93\%$ para $k_m$ (cono de Rotscher a $30^\circ$); el FEA no lineal por contacto confirma $346.07\text{ MPa}$ de precarga inicial, efecto de plano de carga ($C_{\text{nl}} = 0.0111$) y separación de placas en torno a $P \approx 22.5\text{ kN/perno}$ ($5\times$ carga de servicio).

</details>
