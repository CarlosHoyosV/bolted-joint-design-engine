# Case Study 03: Fatigue-Loaded Pressure-Cylinder Head Flange (Multi-Material Steel + Cast Iron)

**Unit System:** SI / **NOM-008-SE-2021** ($\text{mm}$, $\text{N}$, $\text{kN}$, $\text{MPa}$, $\text{GPa}$, $\text{N}\cdot\text{m}$, $\text{kg}$)  
**Methodological References:** *Juvinall & Marshek (2013), Sec. 10.3 (Cyclic Fatigue & Gasket Stiffness Benchmark)* · *Budynas & Nisbett / Shigley (2020), Sec. 8-11, Examples 8-4 & 8-5 (Goodman, Gerber, ASME-Elliptic, Langer)* · *ISO 261/262, ISO 898-1, ISO 4014, ISO 4032, ISO 7089*.

---

## 1. Design Specification

A circular pressure-cylinder head ($D_i = 120.0\text{ mm}$, wall thickness $t_{\text{wall}} = 12.0\text{ mm}$, bolt circle $D_{\text{bc}} = 176.0\text{ mm}$, flange OD $D_o = 216.0\text{ mm}$) is fastened by **$N = 8$ equally spaced ISO through-bolts** clamping a **multi-material stack**:

* **Top Washer:** ISO 7089 plain steel washer ($t_w = 2.5\text{ mm}$, $E = 207\text{ GPa}$)
* **Cover Plate:** **AISI 1020 Steel** ($t_1 = 20.0\text{ mm}$, $E = 207\text{ GPa}$, $\nu = 0.29$)
* **Cylinder Flange:** **ASTM A48 Class 25 Gray Cast Iron** ($t_2 = 20.0\text{ mm}$, $E = 100\text{ GPa}$, $\nu = 0.21$)
* **Bottom Washer:** ISO 7089 plain steel washer ($t_w = 2.5\text{ mm}$, $E = 207\text{ GPa}$)

Internal pressure cycles from $p_{\min} = 0\text{ MPa}$ to $p_{\max} = 10.0\text{ MPa}$ ($100\text{ bar}$), producing $P_{\text{total}} = 113.10\text{ kN}$ ($P_{\max} = 14.137\text{ kN/bolt}$, $P_{\min} = 0$). Target reusable preload is $K_i = 0.75$ ($F_i = 0.75 S_p A_t$) with minimum margins $n_{f,\text{Goodman}} \ge 2.0$, $n_{p,\text{Langer}} \ge 1.20$, and $n_0 \ge 2.0$.

---

## 2. Vector Technical Diagrams (`.svg`)

| Multi-Material Flange Cross-Section & Rotscher Cones | Haigh Fatigue Diagram (Goodman / Gerber / ASME / Langer) |
| :---: | :---: |
| ![Flange Section View](./outputs/flange_section_view.svg) | ![Goodman Diagram](./outputs/goodman_diagram.svg) |

### Preload Ratio ($K_i$) Sensitivity & Gasket Collapse

![Preload Sensitivity Sweep](./outputs/preload_fatigue_sweep.svg)

---

## 3. Comparative Fastener Selection (*Why Selected vs. Rejected*)

The selector evaluated **46 standardized candidates** (**M6–M24** ISO 261/262 × **Property Classes 4.6–12.9** ISO 898-1): **27 passed** and **19 were rejected**.

* **Optimal Recommended Fastener (Standard Fatigue Class 8.8):** **8× ISO 4014 M12 × 1.75 × 60 mm — Class 8.8** ($C = 0.2312$, $F_i = 37.94\text{ kN}$, $T = 91.04\text{ N}\cdot\text{m}$, $\sigma_a = 19.38\text{ MPa}$, $\sigma_m = 469.38\text{ MPa}$, **$n_{f,\text{Goodman}} = 2.64$**, $n_{f,\text{Gerber}} = 3.97$, $n_{f,\text{ASME}} = 3.40$, $n_p = 1.23$, $n_0 = 3.49$).
* **Why M8 / M10 Class 8.8 & M12 Class 5.8 are rejected:** **M8 Class 8.8** fails both separation ($n_0 = 1.45 < 2.0$) and Goodman fatigue ($n_f = 1.36 < 2.0$); **M10 Class 8.8** fails Goodman fatigue ($n_f = 1.92 < 2.0$); **M12 Class 5.8** fails Goodman fatigue ($n_f = 1.75 < 2.0$) and Langer yield ($n_p = 1.17 < 1.20$).
* **Impact of Soft Gasket vs. No Preload (on M12 Class 8.8):**
  * **Metal-to-Metal ($K_i = 0.75$):** $C = 0.2312 \rightarrow \sigma_a = 19.38\text{ MPa} \rightarrow n_{f,\text{Goodman}} = \mathbf{2.64}$.
  * **Soft Compressed-Fiber Gasket ($2\text{ mm}$, $E = 500\text{ MPa}$):** $k_m$ collapses from $1{,}553.5$ to $293.2\text{ MN/m}$, driving $C$ up to $0.6098$, $\sigma_a$ up to $51.13\text{ MPa}$, and $n_{f,\text{Goodman}}$ down to **$\mathbf{1.00}$**.
  * **Unpreloaded ($K_i = 0.0$):** immediate flange separation ($n_0 = 0$, $C_{\text{eff}} = 1.0$), $\sigma_a = \sigma_m = 83.85\text{ MPa}$, $n_{f,\text{Goodman}} = \mathbf{1.33}$.

Full comparative tables: [`selection_table.md`](./outputs/selection_table.md) · [`selection_table.tex`](./outputs/selection_table.tex) *(SI / NOM-008-SE-2021 `booktabs` + `siunitx`)*.

---

## 4. 3-Level Verification: Analytical vs. Linear Elastic FEA vs. Nonlinear Contact FEA

| Parameter (SI / NOM-008-SE-2021) | 1. Analytical (Shigley / Juvinall) | 2. Linear Elastic FEA (`C3D10`) | 3A. Contact FEA Metal-to-Metal | 3B. Contact FEA Soft Gasket |
| :--- | :---: | :---: | :---: | :---: |
| **Bolt stiffness $k_b$** | 467.06 MN/m | 376.15 MN/m | Implicit in 3D bolt | Implicit in 3D bolt |
| **Member stiffness $k_m$** | 1,553.46 MN/m *(Rotscher $30^\circ$)* | 1,713.24 MN/m *(+10.3 %)* | Multi-material `SURFACE TO SURFACE` | `E_gasket = 500 MPa` layer |
| **Initial preload $F_i$ ($P=0$)** | **37,935.0 N** *(0.75 $S_p A_t$)* | *Not included* | **37,941.2 N** *($\Delta T = -335.0\,^\circ\text{C}$)* | **37,931.7 N** *($\Delta T = -383.9\,^\circ\text{C}$)* |
| **Effective stiffness ratio $C$** | **0.2312** *(Metal)* / **0.6098** *(Gasket)* | **0.1800** *(Linear)* | **0.01314** *(VDI 2230 loading-plane)* | **0.10461** *(8.0× jump vs. 3A)* |
| **Min clamping force $F_{m,\min}$** | **27,062.2 N** | — | **23,989.8 N** | **25,273.4 N** |
| **Max bolt load $F_{b,\max}$** | **41,203.0 N** | *Only $P$: 14,137 N* | **38,127.0 N** | **39,410.5 N** |
| **Thread stress $\sigma_{\min}$ ($P=0$)** | **450.00 MPa** | **0.00 MPa** | **446.73 MPa** *(-0.7 %)* | **446.30 MPa** *(-0.8 %)* |
| **Alternating stress $\sigma_a$** | **19.38 MPa** *(Metal)* / **83.85 MPa** *($K_i=0$)* | **83.20 MPa** *(Unpreloaded, -0.8 %)* | **1.10 MPa** | **8.80 MPa** *(8.0× jump vs. 3A)* |
| **Goodman fatigue factor $n_f$** | **2.64** *(Metal)* / **1.00** *(Gasket)* | **1.33** *(Analytical $K_i=0$)* | **46.79** | **5.86** *(8.0× drop vs. 3A)* |

---

## 5. Engineering Conclusions & Practical Takeaways

1. **Final BOM Specification:** For a $10.0\text{ MPa}$ cyclic pressure cylinder ($14.14\text{ kN/bolt}$, $N = 8$), the optimal specification is **8× ISO 4014 M12 × 1.75 × 60 mm Class 8.8** bolts with ISO 7089 washers and ISO 4032 nuts, tightened to **$91.04\text{ N}\cdot\text{m}$** ($F_i = 37.94\text{ kN}$).
2. **Preload Shields Fatigue Life:** Without preload ($K_i = 0$), Level 2 FEA confirms $\sigma_a = 83.20\text{ MPa}$ (vs. $83.85\text{ MPa}$ analytical, $-0.8\%$), causing flange separation and dropping Goodman margin to $n_f = 1.33$. Applying $K_i = 0.75$ reduces analytical $\sigma_a$ by **77%** ($83.85 \to 19.38\text{ MPa}$) and achieves $n_f = 2.64$.
3. **Soft Gaskets Destroy Fatigue Shielding:** Inserting a $2\text{ mm}$ compressed-fiber gasket ($E = 500\text{ MPa}$) collapses $k_m$ by **81%**, raising analytical $C$ from $0.2312$ to $0.6098$ ($n_f = 2.64 \to 1.00$). Level 3B nonlinear contact FEA independently reproduces this **8.0× jump** in both $C_{\text{nl}}$ ($0.01314 \to 0.10461$) and alternating thread stress $\sigma_a$ ($1.10 \to 8.80\text{ MPa}$), demonstrating why high-pressure cyclic flanges require **metal-to-metal contact** with an O-ring groove rather than a full-face soft gasket.

---

## 6. 3D CAD Deliverables & Telemetry

* [`pressure_flange_assembly.FCStd`](./outputs/pressure_flange_assembly.FCStd) — Native parametric FreeCAD 26.3 assembly (34 solids, $11.262\text{ kg}$)
* [`pressure_flange_assembly.step`](./outputs/pressure_flange_assembly.step) — Neutral ISO 10303-21 STEP solid
* [`pressure_flange_assembly.dxf`](./outputs/pressure_flange_assembly.dxf) — 2D CAD exchange drawing
* [`pressure_flange_assembly.stl`](./outputs/pressure_flange_assembly.stl) — 3D tessellated mesh (10,520 facets)
* [`metrics.json`](./outputs/metrics.json) · [`fea_metrics.json`](./outputs/fea_metrics.json)

---

<details>
<summary>Resumen en Español (Caso de Estudio 03)</summary>

<br>

Diseño y verificación a **fatiga cíclica en 3 niveles** (SI / **NOM-008-SE-2021**) de una brida circular de cilindro a presión ($D_i = 120\text{ mm}$, $p(t) \in [0, 10]\text{ MPa}$, $N = 8$ pernos, $P_{\max} = 14.14\text{ kN/perno}$) con pila multimaterial (**tapa de acero AISI 1020** $20\text{ mm}$ + **brida de hierro gris ASTM A48 Clase 25** $20\text{ mm}$ + arandelas ISO 7089).

* **Selección óptima:** **8× M12 × 1.75 × 60 mm Clase 8.8** ($F_i = 37.94\text{ kN}$, $T = 91.04\text{ N}\cdot\text{m}$, $n_{f,\text{Goodman}} = 2.64$, $n_{f,\text{Gerber}} = 3.97$, $n_{f,\text{ASME}} = 3.40$, $n_p = 1.23$, $n_0 = 3.49$).
* **Efecto de empaque blando vs. precarga:** Un empaque de fibra ($E = 500\text{ MPa}$) eleva $C$ de $0.2312$ a $0.6098$ y cae a $n_f = 1.00$; el FEA de contacto no lineal Nivel 3B confirma un salto de **8.0×** en $\sigma_a$ y $C_{\text{nl}}$ respecto a la junta metal-a-metal (Nivel 3A).

</details>
