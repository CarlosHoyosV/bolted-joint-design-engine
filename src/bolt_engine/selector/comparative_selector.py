"""Comparative selector across ISO 261/262 diameters (M6-M24) and ISO 898-1 classes."""

from __future__ import annotations

from dataclasses import dataclass

from ..solvers import AxialJointResult, JointLayer, solve_axial_joint
from ..standards import ISO_COARSE_THREADS, ISO_PROPERTY_CLASSES


@dataclass(frozen=True)
class CandidateEvaluation:
    """Evaluation record for one (diameter, property class) candidate."""

    size_key: str
    designation: str
    grade_code: str
    result: AxialJointResult
    passed: bool
    status: str
    rationale_es: str
    rationale_en: str


@dataclass(frozen=True)
class SelectionSummary:
    """Full comparative matrix and recommended fastener."""

    recommended: CandidateEvaluation
    evaluations: tuple[CandidateEvaluation, ...]
    total_evaluated: int
    total_passed: int
    total_rejected: int


def evaluate_iso_matrix(
    plate_layers: list[JointLayer],
    service_load_P_N: float,
    design_factor_nd: float = 4.0,
    n_0_min: float = 1.5,
    preload_ratio_Ki: float = 0.90,
    torque_K: float = 0.20,
    preferred_grade: str | None = "5.8",
    top_washer: bool = True,
    bottom_washer: bool = True,
) -> SelectionSummary:
    """Sweep M6-M24 x ISO 898-1 classes and classify every candidate with explicit rationale."""
    raw_results: list[tuple[str, str, AxialJointResult, bool, str, str]] = []

    for size_key, thread in ISO_COARSE_THREADS.items():
        for grade_code, prop_class in ISO_PROPERTY_CLASSES.items():
            if not prop_class.is_valid_for_diameter(thread.d_mm):
                continue

            res = solve_axial_joint(
                size_key=size_key,
                grade_code=grade_code,
                plate_layers=plate_layers,
                service_load_P_N=service_load_P_N,
                design_factor_nd=design_factor_nd,
                preload_ratio_Ki=preload_ratio_Ki,
                torque_K=torque_K,
                top_washer=top_washer,
                bottom_washer=bottom_washer,
            )

            # Check rejection criteria
            if res.n_static_area < design_factor_nd:
                passed = False
                reason_es = (
                    f"DESCARTADO — Fluencia de prueba (At={thread.At_mm2:.1f} < "
                    f"At_req={res.At_req_mm2:.1f} mm², n_est={res.n_static_area:.2f} < {design_factor_nd:.1f})"
                )
                reason_en = (
                    f"REJECTED — Insufficient proof area (At={thread.At_mm2:.1f} < "
                    f"At_req={res.At_req_mm2:.1f} mm², n={res.n_static_area:.2f} < {design_factor_nd:.1f})"
                )
            elif res.n_p < 1.0:
                passed = False
                reason_es = f"DESCARTADO — Excede carga de prueba bajo precarga + servicio (n_p={res.n_p:.2f} < 1.0)"
                reason_en = f"REJECTED — Exceeds proof load under preload + service (n_p={res.n_p:.2f} < 1.0)"
            elif res.n_0 < n_0_min:
                passed = False
                reason_es = f"DESCARTADO — Riesgo de separación de junta (n_0={res.n_0:.2f} < {n_0_min:.1f})"
                reason_en = f"REJECTED — Joint separation risk (n_0={res.n_0:.2f} < {n_0_min:.1f})"
            else:
                passed = True
                reason_es = "APROBADO"
                reason_en = "PASSED"

            raw_results.append((size_key, grade_code, res, passed, reason_es, reason_en))

    passing = [item for item in raw_results if item[3]]
    if not passing:
        raise ValueError("No ISO fastener candidate satisfied all design criteria.")

    # Select optimal recommended candidate:
    # If preferred_grade has passing candidates, pick smallest diameter in preferred_grade;
    # otherwise pick minimum cost-weighted mass (assembly_mass_g * cost_index).
    preferred_passing = [item for item in passing if item[1] == preferred_grade] if preferred_grade else []
    if preferred_passing:
        best = min(preferred_passing, key=lambda x: (x[2].thread.d_mm, x[2].assembly_mass_g))
    else:
        best = min(passing, key=lambda x: (x[2].assembly_mass_g * x[2].prop_class.cost_index, x[2].thread.d_mm))

    best_d = best[2].thread.d_mm
    best_grade = best[1]
    best_cost = best[2].prop_class.cost_index

    evaluations: list[CandidateEvaluation] = []
    for size_key, grade_code, res, passed, reason_es, reason_en in raw_results:
        if not passed:
            status = "REJECTED"
            r_es, r_en = reason_es, reason_en
        elif size_key == best[0] and grade_code == best_grade:
            status = "OPTIMAL RECOMMENDED"
            r_es = (
                f"ÓPTIMO RECOMENDADO — Mínimo diámetro/masa en clase económica {grade_code} "
                f"(n_est={res.n_static_area:.2f}, n_0={res.n_0:.2f})"
            )
            r_en = (
                f"OPTIMAL RECOMMENDED — Minimum diameter/mass in economical class {grade_code} "
                f"(n_stat={res.n_static_area:.2f}, n_0={res.n_0:.2f})"
            )
        elif res.thread.d_mm < best_d and res.prop_class.cost_index > best_cost:
            status = "PASSED (Compact alternative)"
            r_es = (
                f"APROBADO — Alternativa compacta de alta resistencia (clase {grade_code}, "
                f"mayor costo unitario que clase {best_grade})"
            )
            r_en = (
                f"PASSED — Compact high-strength alternative (class {grade_code}, "
                f"higher unit cost than class {best_grade})"
            )
        elif res.thread.d_mm == best_d and res.prop_class.cost_index > best_cost:
            status = "PASSED (Over-specified)"
            r_es = f"APROBADO — Sobre-especificado en resistencia (clase {grade_code} innecesaria para carga estática)"
            r_en = f"PASSED — Over-specified strength (class {grade_code} unnecessary for static load)"
        elif res.thread.d_mm == best_d and res.prop_class.cost_index < best_cost:
            status = "PASSED (Lower class)"
            r_es = f"APROBADO — Clase {grade_code} válida con menor margen"
            r_en = f"PASSED — Lower class {grade_code} valid with smaller margin"
        else:
            status = "PASSED (Oversized)"
            r_es = f"APROBADO — Sobredimensionado en diámetro y masa ({res.assembly_mass_g:.1f} g vs. {best[2].assembly_mass_g:.1f} g)"
            r_en = f"PASSED — Oversized in diameter and mass ({res.assembly_mass_g:.1f} g vs. {best[2].assembly_mass_g:.1f} g)"

        evaluations.append(
            CandidateEvaluation(
                size_key=size_key,
                designation=res.thread.designation,
                grade_code=grade_code,
                result=res,
                passed=passed,
                status=status,
                rationale_es=r_es,
                rationale_en=r_en,
            )
        )

    rec_eval = next(e for e in evaluations if e.status == "OPTIMAL RECOMMENDED")
    return SelectionSummary(
        recommended=rec_eval,
        evaluations=tuple(evaluations),
        total_evaluated=len(evaluations),
        total_passed=len(passing),
        total_rejected=len(evaluations) - len(passing),
    )


def export_markdown_table(summary: SelectionSummary, subset_grades: tuple[str, ...] | None = None) -> str:
    """Render comparative selection matrix as an English-first Markdown table."""
    lines = [
        "| ISO Thread | Class | $A_t$ (mm²) | $S_p$ (MPa) | $F_i$ (kN) | $T$ (N·m) | $n_{\\text{stat}}$ | $n_p$ | $n_0$ | Mass (g) | Status & Engineering Rationale |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for ev in summary.evaluations:
        if subset_grades and ev.grade_code not in subset_grades:
            continue
        r = ev.result
        lines.append(
            f"| **{ev.designation}** | {ev.grade_code} | {r.thread.At_mm2:.1f} | {r.prop_class.Sp_MPa:.0f} | "
            f"{r.preload_Fi_N / 1000.0:.2f} | {r.torque_T_Nm:.1f} | {r.n_static_area:.2f} | "
            f"{r.n_p:.2f} | {r.n_0:.2f} | {r.assembly_mass_g:.1f} | {ev.rationale_en} |"
        )
    return "\n".join(lines)


def export_latex_table(summary: SelectionSummary, grade_filter: str = "5.8") -> str:
    """Render NOM-008-SE-2021 compliant English-first LaTeX table (booktabs + siunitx)."""
    rows = [ev for ev in summary.evaluations if ev.grade_code == grade_filter]
    lines = [
        "% Auto-generated by bolted-joint-design-engine (SI / NOM-008-SE-2021)",
        "\\begin{table}[htbp]",
        "  \\centering",
        f"  \\caption{{ISO 261/262 fastener selection comparison in Property Class {grade_filter} (ISO 898-1)}}",
        f"  \\label{{tab:bolt_selection_class_{grade_filter.replace('.', '_')}}}",
        "  \\begin{tabular}{l S[table-format=3.1] S[table-format=2.2] S[table-format=3.1] S[table-format=2.2] S[table-format=2.2] S[table-format=3.1] l}",
        "    \\toprule",
        "    {ISO Thread} & {$A_t$ (\\si{\\milli\\meter\\squared})} & {$F_i$ (\\si{\\kilo\\newton})} & {$T$ (\\si{\\newton\\meter})} & {$n_{\\text{stat}}$} & {$n_0$} & {Mass (\\si{\\gram})} & {Status} \\\\",
        "    \\midrule",
    ]
    for ev in rows:
        r = ev.result
        dictamen = ev.status.replace("OPTIMAL RECOMMENDED", "\\textbf{Optimal}")
        desig_tex = ev.designation.replace("x", " $\\times$ ")
        lines.append(
            f"    {desig_tex} & {r.thread.At_mm2:.1f} & "
            f"{r.preload_Fi_N / 1000.0:.2f} & {r.torque_T_Nm:.1f} & "
            f"{r.n_static_area:.2f} & {r.n_0:.2f} & {r.assembly_mass_g:.1f} & {dictamen} \\\\"
        )
    lines.extend([
        "    \\bottomrule",
        "  \\end{tabular}",
        "\\end{table}",
    ])
    return "\n".join(lines)
