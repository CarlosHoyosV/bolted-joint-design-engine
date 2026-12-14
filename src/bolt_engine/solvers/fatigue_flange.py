"""Analytical fatigue solver for multi-material pressure-cylinder flange bolted joints.

Implements Juvinall & Marshek (2013) Sec. 10.3 & Shigley (2020) Examples 8-4 / 8-5:
- Multi-material Rotscher 30-degree stiffness stack (via solve_axial_joint)
- Alternating & mean bolt stress (sigma_a, sigma_m, sigma_i, sigma_max)
- Modified Goodman, Gerber (Eq. 8-39), ASME-Elliptic (Eq. 8-40), and Langer static yield
- Comparative ISO 261/262 x ISO 898-1 matrix selection + gasket & unpreloaded studies
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..standards import ISO_COARSE_THREADS, ISO_PROPERTY_CLASSES
from .axial_joint import AxialJointResult, JointLayer, solve_axial_joint


@dataclass(frozen=True)
class FatigueBoltResult:
    """Complete analytical fatigue and static safety result for one bolt configuration."""

    label: str
    axial: AxialJointResult
    C_effective: float
    sigma_i_MPa: float
    sigma_a_MPa: float
    sigma_m_MPa: float
    sigma_max_MPa: float
    nf_goodman: float
    nf_gerber: float
    nf_asme_elliptic: float
    np_langer: float
    n0_separation: float
    is_preloaded: bool


@dataclass(frozen=True)
class FatigueCandidateEvaluation:
    """Evaluation record for one (diameter, property class) fatigue candidate."""

    size_key: str
    designation: str
    grade_code: str
    result: FatigueBoltResult
    passed: bool
    status: str
    rationale_es: str
    rationale_en: str


@dataclass(frozen=True)
class FatigueSelectionSummary:
    """Full comparative fatigue matrix and recommended fastener."""

    recommended: FatigueCandidateEvaluation
    evaluations: tuple[FatigueCandidateEvaluation, ...]
    total_evaluated: int
    total_passed: int
    total_rejected: int


@dataclass(frozen=True)
class PreloadSweepPoint:
    """Safety factors at a specific preload ratio Ki."""

    Ki: float
    preload_Fi_N: float
    sigma_i_MPa: float
    sigma_a_MPa: float
    sigma_m_MPa: float
    nf_goodman: float
    np_langer: float
    n0_separation: float
    separates: bool


@dataclass(frozen=True)
class FatigueFlangeStudyResult:
    """Complete Case 03 pressure-cylinder flange fatigue study."""

    bore_Di_mm: float
    wall_thickness_mm: float
    bolt_circle_Dbc_mm: float
    flange_od_Do_mm: float
    num_bolts: int
    pressure_max_MPa: float
    pressure_min_MPa: float
    total_load_P_max_N: float
    bolt_load_P_max_N: float
    selection: FatigueSelectionSummary
    baseline_metal: FatigueBoltResult
    soft_gasket: FatigueBoltResult
    unpreloaded: FatigueBoltResult
    preload_sweep: tuple[PreloadSweepPoint, ...]


def solve_fatigue_bolt(
    size_key: str,
    grade_code: str,
    plate_layers: list[JointLayer],
    service_load_P_max_N: float,
    preload_ratio_Ki: float = 0.75,
    torque_K: float = 0.20,
    top_washer: bool = True,
    bottom_washer: bool = True,
    label: str = "Preloaded",
    bolt_length_mm: float | None = None,
) -> FatigueBoltResult:
    """Solve cyclic bolt fatigue (P_min = 0 to P_max) using Goodman, Gerber, ASME, and Langer."""
    axial = solve_axial_joint(
        size_key=size_key,
        grade_code=grade_code,
        plate_layers=plate_layers,
        service_load_P_N=service_load_P_max_N,
        design_factor_nd=2.0,
        preload_ratio_Ki=preload_ratio_Ki,
        torque_K=torque_K,
        top_washer=top_washer,
        bottom_washer=bottom_washer,
        bolt_length_mm=bolt_length_mm,
    )
    At = axial.thread.At_mm2
    Se = axial.prop_class.Se_MPa
    Sut = axial.prop_class.Sut_MPa
    Sp = axial.prop_class.Sp_MPa

    is_preloaded = preload_ratio_Ki > 1e-9
    if is_preloaded:
        C_eff = axial.stiffness_constant_C
        sigma_i = axial.preload_Fi_N / At
        n0_sep = axial.n_0
    else:
        # Without preload, members separate immediately and bolt carries 100% of P_max
        C_eff = 1.0
        sigma_i = 0.0
        n0_sep = 0.0

    sigma_a = (C_eff * service_load_P_max_N) / (2.0 * At)
    sigma_m = sigma_i + sigma_a
    sigma_max = sigma_i + 2.0 * sigma_a

    nf_goodman = (Se * (Sut - sigma_i)) / (sigma_a * (Sut + Se))

    gerber_disc = Sut ** 2 + 4.0 * Se * (Se + sigma_i)
    nf_gerber = (1.0 / (2.0 * sigma_a * Se)) * (
        Sut * math.sqrt(gerber_disc) - (Sut ** 2) - 2.0 * sigma_i * Se
    )

    asme_rad = max((Sp ** 2) + (Se ** 2) - (sigma_i ** 2), 0.0)
    nf_asme = (Se / (sigma_a * ((Sp ** 2) + (Se ** 2)))) * (
        Sp * math.sqrt(asme_rad) - sigma_i * Se
    )

    np_langer = Sp / sigma_max

    return FatigueBoltResult(
        label=label,
        axial=axial,
        C_effective=C_eff,
        sigma_i_MPa=sigma_i,
        sigma_a_MPa=sigma_a,
        sigma_m_MPa=sigma_m,
        sigma_max_MPa=sigma_max,
        nf_goodman=nf_goodman,
        nf_gerber=nf_gerber,
        nf_asme_elliptic=nf_asme,
        np_langer=np_langer,
        n0_separation=n0_sep,
        is_preloaded=is_preloaded,
    )


def evaluate_fatigue_iso_matrix(
    plate_layers: list[JointLayer],
    service_load_P_max_N: float,
    nf_min: float = 2.0,
    np_min: float = 1.20,
    n0_min: float = 2.0,
    preload_ratio_Ki: float = 0.75,
    torque_K: float = 0.20,
    preferred_grade: str | None = "8.8",
    top_washer: bool = True,
    bottom_washer: bool = True,
) -> FatigueSelectionSummary:
    """Sweep M6-M24 x ISO 898-1 classes against Goodman fatigue, Langer yield, and separation."""
    raw: list[tuple[str, str, FatigueBoltResult, bool, str, str]] = []

    for size_key, thread in ISO_COARSE_THREADS.items():
        for grade_code, prop_class in ISO_PROPERTY_CLASSES.items():
            if not prop_class.is_valid_for_diameter(thread.d_mm):
                continue

            res = solve_fatigue_bolt(
                size_key=size_key,
                grade_code=grade_code,
                plate_layers=plate_layers,
                service_load_P_max_N=service_load_P_max_N,
                preload_ratio_Ki=preload_ratio_Ki,
                torque_K=torque_K,
                top_washer=top_washer,
                bottom_washer=bottom_washer,
                label=f"{thread.designation} Class {grade_code}",
            )

            if res.n0_separation < n0_min:
                passed = False
                r_es = f"DESCARTADO — Separación de brida (n_0={res.n0_separation:.2f} < {n0_min:.1f})"
                r_en = f"REJECTED — Flange separation risk (n_0={res.n0_separation:.2f} < {n0_min:.1f})"
            elif res.nf_goodman < nf_min:
                passed = False
                r_es = f"DESCARTADO — Fatiga Goodman insuficiente (n_f={res.nf_goodman:.2f} < {nf_min:.1f})"
                r_en = f"REJECTED — Insufficient Goodman fatigue margin (n_f={res.nf_goodman:.2f} < {nf_min:.1f})"
            elif res.np_langer < np_min:
                passed = False
                r_es = f"DESCARTADO — Fluencia Langer insuficiente (n_p={res.np_langer:.2f} < {np_min:.2f})"
                r_en = f"REJECTED — Insufficient Langer proof margin (n_p={res.np_langer:.2f} < {np_min:.2f})"
            else:
                passed = True
                r_es = "APROBADO"
                r_en = "PASSED"

            raw.append((size_key, grade_code, res, passed, r_es, r_en))

    passing = [item for item in raw if item[3]]
    if not passing:
        raise ValueError("No ISO fastener candidate satisfied all fatigue and separation criteria.")

    pref_passing = [item for item in passing if item[1] == preferred_grade] if preferred_grade else []
    if pref_passing:
        best = min(pref_passing, key=lambda x: (x[2].axial.thread.d_mm, x[2].axial.assembly_mass_g))
    else:
        best = min(
            passing,
            key=lambda x: (x[2].axial.assembly_mass_g * x[2].axial.prop_class.cost_index, x[2].axial.thread.d_mm),
        )

    best_d = best[2].axial.thread.d_mm
    best_grade = best[1]
    best_cost = best[2].axial.prop_class.cost_index

    evaluations: list[FatigueCandidateEvaluation] = []
    for size_key, grade_code, res, passed, r_es, r_en in raw:
        if not passed:
            status = "REJECTED"
        elif size_key == best[0] and grade_code == best_grade:
            status = "OPTIMAL RECOMMENDED"
            r_es = (
                f"ÓPTIMO RECOMENDADO — Mínimo diámetro en clase estándar de fatiga {grade_code} "
                f"(n_f={res.nf_goodman:.2f}, n_p={res.np_langer:.2f}, n_0={res.n0_separation:.2f})"
            )
            r_en = (
                f"OPTIMAL RECOMMENDED — Minimum diameter in standard fatigue class {grade_code} "
                f"(n_f={res.nf_goodman:.2f}, n_p={res.np_langer:.2f}, n_0={res.n0_separation:.2f})"
            )
        elif res.axial.thread.d_mm < best_d and res.axial.prop_class.cost_index > best_cost:
            status = "PASSED (Compact alternative)"
            r_es = f"APROBADO — Alternativa compacta de mayor resistencia (clase {grade_code})"
            r_en = f"PASSED — Compact high-strength alternative (class {grade_code})"
        elif res.axial.thread.d_mm == best_d and res.axial.prop_class.cost_index > best_cost:
            status = "PASSED (Over-specified)"
            r_es = f"APROBADO — Sobre-especificado en resistencia (clase {grade_code})"
            r_en = f"PASSED — Over-specified strength (class {grade_code})"
        elif res.axial.thread.d_mm == best_d and res.axial.prop_class.cost_index < best_cost:
            status = "PASSED (Lower class)"
            r_es = f"APROBADO — Clase {grade_code} válida"
            r_en = f"PASSED — Lower class {grade_code} valid"
        else:
            status = "PASSED (Oversized)"
            r_es = (
                f"APROBADO — Sobredimensionado en diámetro y masa "
                f"({res.axial.assembly_mass_g:.1f} g vs. {best[2].axial.assembly_mass_g:.1f} g)"
            )
            r_en = (
                f"PASSED — Oversized in diameter and mass "
                f"({res.axial.assembly_mass_g:.1f} g vs. {best[2].axial.assembly_mass_g:.1f} g)"
            )

        evaluations.append(
            FatigueCandidateEvaluation(
                size_key=size_key,
                designation=res.axial.thread.designation,
                grade_code=grade_code,
                result=res,
                passed=passed,
                status=status,
                rationale_es=r_es,
                rationale_en=r_en,
            )
        )

    rec = next(e for e in evaluations if e.status == "OPTIMAL RECOMMENDED")
    return FatigueSelectionSummary(
        recommended=rec,
        evaluations=tuple(evaluations),
        total_evaluated=len(evaluations),
        total_passed=len(passing),
        total_rejected=len(evaluations) - len(passing),
    )


def solve_fatigue_flange_study(
    bore_Di_mm: float = 120.0,
    wall_thickness_mm: float = 12.0,
    bolt_circle_Dbc_mm: float = 176.0,
    flange_od_Do_mm: float = 216.0,
    num_bolts: int = 8,
    pressure_max_MPa: float = 10.0,
    pressure_min_MPa: float = 0.0,
    cover_thickness_mm: float = 20.0,
    flange_thickness_mm: float = 20.0,
    gasket_thickness_mm: float = 2.0,
    preload_ratio_Ki: float = 0.75,
) -> FatigueFlangeStudyResult:
    """Solve the full multi-material pressure-cylinder flange fatigue study."""
    area_bore_mm2 = math.pi * (bore_Di_mm ** 2) / 4.0
    total_load_P_max_N = pressure_max_MPa * area_bore_mm2
    bolt_load_P_max_N = total_load_P_max_N / num_bolts

    metal_layers = [
        JointLayer("Steel Cover (AISI 1020)", cover_thickness_mm, 207000.0, "AISI_1020_STEEL"),
        JointLayer("Cast Iron Flange (ASTM A48 G25)", flange_thickness_mm, 100000.0, "GRAY_CAST_IRON_G25"),
    ]

    selection = evaluate_fatigue_iso_matrix(
        plate_layers=metal_layers,
        service_load_P_max_N=bolt_load_P_max_N,
        nf_min=2.0,
        np_min=1.20,
        n0_min=2.0,
        preload_ratio_Ki=preload_ratio_Ki,
        preferred_grade="8.8",
    )

    rec_size = selection.recommended.size_key
    rec_grade = selection.recommended.grade_code
    baseline_metal = selection.recommended.result

    gasket_layers = [
        JointLayer("Steel Cover (AISI 1020)", cover_thickness_mm, 207000.0, "AISI_1020_STEEL"),
        JointLayer("Compressed Fiber Gasket", gasket_thickness_mm, 500.0, "COMPRESSED_FIBER_GASKET"),
        JointLayer("Cast Iron Flange (ASTM A48 G25)", flange_thickness_mm, 100000.0, "GRAY_CAST_IRON_G25"),
    ]
    soft_gasket = solve_fatigue_bolt(
        size_key=rec_size,
        grade_code=rec_grade,
        plate_layers=gasket_layers,
        service_load_P_max_N=bolt_load_P_max_N,
        preload_ratio_Ki=preload_ratio_Ki,
        label=f"Soft Gasket ({gasket_thickness_mm:.0f} mm)",
    )

    unpreloaded = solve_fatigue_bolt(
        size_key=rec_size,
        grade_code=rec_grade,
        plate_layers=metal_layers,
        service_load_P_max_N=bolt_load_P_max_N,
        preload_ratio_Ki=0.0,
        label="Unpreloaded (Ki = 0)",
    )

    ki_values = (0.0, 0.25, 0.40, 0.55, 0.65, 0.75, 0.85, 0.90)
    sweep: list[PreloadSweepPoint] = []
    for ki in ki_values:
        pt = solve_fatigue_bolt(
            size_key=rec_size,
            grade_code=rec_grade,
            plate_layers=metal_layers,
            service_load_P_max_N=bolt_load_P_max_N,
            preload_ratio_Ki=ki,
            label=f"Ki={ki:.2f}",
        )
        sweep.append(
            PreloadSweepPoint(
                Ki=ki,
                preload_Fi_N=pt.axial.preload_Fi_N,
                sigma_i_MPa=pt.sigma_i_MPa,
                sigma_a_MPa=pt.sigma_a_MPa,
                sigma_m_MPa=pt.sigma_m_MPa,
                nf_goodman=pt.nf_goodman,
                np_langer=pt.np_langer,
                n0_separation=pt.n0_separation,
                separates=(pt.n0_separation < 1.0),
            )
        )

    return FatigueFlangeStudyResult(
        bore_Di_mm=bore_Di_mm,
        wall_thickness_mm=wall_thickness_mm,
        bolt_circle_Dbc_mm=bolt_circle_Dbc_mm,
        flange_od_Do_mm=flange_od_Do_mm,
        num_bolts=num_bolts,
        pressure_max_MPa=pressure_max_MPa,
        pressure_min_MPa=pressure_min_MPa,
        total_load_P_max_N=total_load_P_max_N,
        bolt_load_P_max_N=bolt_load_P_max_N,
        selection=selection,
        baseline_metal=baseline_metal,
        soft_gasket=soft_gasket,
        unpreloaded=unpreloaded,
        preload_sweep=tuple(sweep),
    )


def export_fatigue_markdown_table(summary: FatigueSelectionSummary) -> str:
    """Export key candidates from the comparative fatigue matrix to Markdown."""
    lines = [
        "| Thread (ISO 261) | Class | $C$ | $F_i$ (kN) | $\\sigma_a$ (MPa) | $n_f$ (Goodman) | $n_f$ (Gerber) | $n_f$ (ASME) | $n_p$ | $n_0$ | Status |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    focus_sizes = {"M8", "M10", "M12", "M14", "M16"}
    for ev in summary.evaluations:
        if ev.size_key not in focus_sizes:
            continue
        r = ev.result
        ax = r.axial
        lines.append(
            f"| **{ev.designation}** | {ev.grade_code} | {r.C_effective:.4f} | "
            f"{ax.preload_Fi_N / 1e3:.2f} | {r.sigma_a_MPa:.2f} | **{r.nf_goodman:.2f}** | "
            f"{r.nf_gerber:.2f} | {r.nf_asme_elliptic:.2f} | {r.np_langer:.2f} | "
            f"{r.n0_separation:.2f} | {ev.status} — {ev.rationale_en} |"
        )
    return "\n".join(lines)


def export_fatigue_latex_table(summary: FatigueSelectionSummary) -> str:
    """Export SI / NOM-008-SE-2021 booktabs + siunitx LaTeX table for Case 03."""
    rows = []
    focus_sizes = {"M8", "M10", "M12", "M14", "M16"}
    focus_grades = {"5.8", "8.8", "9.8", "10.9"}
    for ev in summary.evaluations:
        if ev.size_key not in focus_sizes or ev.grade_code not in focus_grades:
            continue
        r = ev.result
        ax = r.axial
        status_tex = r"\textbf{Recommended}" if ev.status == "OPTIMAL RECOMMENDED" else (
            "Passed" if ev.passed else "Rejected"
        )
        rows.append(
            f"        {ev.designation} & {ev.grade_code} & \\num{{{r.C_effective:.4f}}} & "
            f"\\num{{{ax.preload_Fi_N / 1e3:.2f}}} & \\num{{{r.sigma_a_MPa:.2f}}} & "
            f"\\num{{{r.nf_goodman:.2f}}} & \\num{{{r.nf_gerber:.2f}}} & "
            f"\\num{{{r.np_langer:.2f}}} & \\num{{{r.n0_separation:.2f}}} & {status_tex} \\\\"
        )

    body = "\n".join(rows)
    return "\n".join(
        [
            r"\begin{table}[htbp]",
            r"    \centering",
            r"    \caption{Comparative ISO 261/898-1 Fatigue Fastener Selection for Pressure-Cylinder Flange (SI / NOM-008-SE-2021)}",
            r"    \label{tab:case03_fatigue_selection}",
            r"    \begin{tabular}{llcccccccc}",
            r"        \toprule",
            r"        Thread & Class & $C$ & $F_i$ (\si{\kilo\newton}) & $\sigma_a$ (\si{\mega\pascal}) & $n_{f,\text{Good}}$ & $n_{f,\text{Gerb}}$ & $n_p$ & $n_0$ & Verdict \\",
            r"        \midrule",
            body,
            r"        \bottomrule",
            r"    \end{tabular}",
            r"\end{table}",
        ]
    )
