"""Analytical eccentric wall-mounted bracket solver (Juvinall 10.4 & 10.5, SI / NOM-008-SE-2021)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..standards import ISO_COARSE_THREADS, ISO_PROPERTY_CLASSES


@dataclass(frozen=True)
class BoltPosition:
    """2D coordinate of a bolt on the wall mounting plane (mm)."""

    label: str
    x_mm: float
    y_mm: float


@dataclass(frozen=True)
class BoltForceResult:
    """Force and stress breakdown for a single bolt in the bracket group."""

    label: str
    x_mm: float
    y_mm: float
    r_mm: float
    tension_overload_N: float
    tension_service_N: float
    primary_shear_x_N: float
    primary_shear_y_N: float
    secondary_shear_x_N: float
    secondary_shear_y_N: float
    secondary_shear_mag_N: float
    resultant_shear_overload_N: float
    resultant_shear_service_N: float
    equivalent_vm_force_N: float


@dataclass(frozen=True)
class BracketCandidateEvaluation:
    """Comparative evaluation of one (ISO diameter, ISO 898-1 class) for Modes A & B."""

    size_key: str
    designation: str
    grade_code: str
    d_mm: float
    At_mm2: float
    Ad_mm2: float
    Sp_MPa: float
    mode_a_passed: bool
    mode_a_status: str
    mode_b_passed: bool
    mode_b_status: str
    vm_stress_overload_MPa: float
    friction_reserve_N: float


@dataclass(frozen=True)
class EccentricBracketResult:
    """Complete analytical solution for Mode A (friction) and Mode B (eccentric shear + tension)."""

    bolts: tuple[BoltForceResult, ...]
    centroid_x_mm: float
    centroid_y_mm: float
    sum_r2_mm2: float
    service_load_N: float
    design_factor_nd: float
    overload_N: float
    arm_z_mm: float
    eccentricity_x_mm: float
    torque_overload_Nmm: float
    critical_bolt_label: str

    # Mode A (Juvinall 10.4 — friction-carried shear)
    mode_a_max_tension_N: float
    mode_a_At_req_mm2: float
    mode_a_recommended_size: str
    mode_a_recommended_grade: str
    mode_a_friction_available_N: float

    # Mode B (Juvinall 10.5 — combined tension + eccentric shear Von Mises)
    mode_b_max_shear_N: float
    mode_b_eq_vm_force_N: float
    mode_b_A_req_mm2: float
    mode_b_d_req_mm: float
    mode_b_recommended_size: str
    mode_b_recommended_grade: str

    evaluations: tuple[BracketCandidateEvaluation, ...]


def solve_eccentric_bracket(
    bolts: list[BoltPosition],
    service_load_N: float = 24000.0,
    design_factor_nd: float = 6.0,
    arm_z_mm: float = 500.0,
    eccentricity_x_mm: float = 150.0,
    pivot_y_mm: float = 0.0,
    friction_mu: float = 0.40,
    retained_preload_ratio: float = 0.55,
    target_Sp_MPa: float = 650.0,
) -> EccentricBracketResult:
    """Solve 3-bolt eccentric wall-bracket under Mode A (friction) and Mode B (Von Mises)."""
    n_bolts = len(bolts)
    overload_N = service_load_N * design_factor_nd

    # Centroid of bolt group
    xc = sum(b.x_mm for b in bolts) / n_bolts
    yc = sum(b.y_mm for b in bolts) / n_bolts

    # Mode A: rigid pivoting about bottom edge y = pivot_y_mm
    y_eff = [b.y_mm - pivot_y_mm for b in bolts]
    y_max = max(y_eff)
    sum_y2 = sum(y ** 2 for y in y_eff)
    f_max_tension = (overload_N * arm_z_mm * y_max) / sum_y2

    # Mode B: primary + secondary torsional shear about centroid (xc, yc)
    dx_list = [b.x_mm - xc for b in bolts]
    dy_list = [b.y_mm - yc for b in bolts]
    r_list = [math.hypot(dx, dy) for dx, dy in zip(dx_list, dy_list)]
    sum_r2 = sum(r ** 2 for r in r_list)

    # Load acts downward (-Y) at x = xc + eccentricity_x_mm -> CW torque T > 0
    torque_Nmm = overload_N * eccentricity_x_mm
    f_prim_y = -overload_N / n_bolts

    bolt_results: list[BoltForceResult] = []
    for b, ye, dx, dy, r in zip(bolts, y_eff, dx_list, dy_list, r_list):
        t_ov = f_max_tension * (ye / y_max)
        t_serv = t_ov / design_factor_nd

        # CW torque tangential direction: (dy, -dx)
        f2_x = (torque_Nmm / sum_r2) * dy
        f2_y = (torque_Nmm / sum_r2) * (-dx)
        f2_mag = math.hypot(f2_x, f2_y)

        vx = f2_x
        vy = f_prim_y + f2_y
        v_res_ov = math.hypot(vx, vy)
        v_res_serv = v_res_ov / design_factor_nd
        f_eq = math.sqrt(t_ov ** 2 + 3.0 * (v_res_ov ** 2))

        bolt_results.append(
            BoltForceResult(
                label=b.label,
                x_mm=b.x_mm,
                y_mm=b.y_mm,
                r_mm=round(r, 2),
                tension_overload_N=round(t_ov, 1),
                tension_service_N=round(t_serv, 1),
                primary_shear_x_N=0.0,
                primary_shear_y_N=round(f_prim_y, 1),
                secondary_shear_x_N=round(f2_x, 1),
                secondary_shear_y_N=round(f2_y, 1),
                secondary_shear_mag_N=round(f2_mag, 1),
                resultant_shear_overload_N=round(v_res_ov, 1),
                resultant_shear_service_N=round(v_res_serv, 1),
                equivalent_vm_force_N=round(f_eq, 1),
            )
        )

    crit_bolt = max(bolt_results, key=lambda br: br.equivalent_vm_force_N)

    mode_a_At_req = f_max_tension / target_Sp_MPa
    mode_b_A_req = crit_bolt.equivalent_vm_force_N / target_Sp_MPa
    mode_b_d_req = math.sqrt(4.0 * mode_b_A_req / math.pi)

    # Comparative sweep across ISO diameters M10-M24 x ISO 898-1 classes
    sweep_sizes = ("M10", "M12", "M14", "M16", "M20", "M24")
    evaluations: list[BracketCandidateEvaluation] = []
    for sk in sweep_sizes:
        th = ISO_COARSE_THREADS[sk]
        for gc, pc in ISO_PROPERTY_CLASSES.items():
            if not pc.is_valid_for_diameter(th.d_mm):
                continue

            # Mode A check: tension in threaded area At + friction shear >= service load
            sigma_a = f_max_tension / th.At_mm2
            f_fric = n_bolts * retained_preload_ratio * pc.Sp_MPa * th.At_mm2 * friction_mu
            a_ok = (sigma_a <= pc.Sp_MPa) and (f_fric >= service_load_N)
            if sigma_a > pc.Sp_MPa:
                a_stat = f"REJECTED (σ={sigma_a:.0f} > Sp={pc.Sp_MPa:.0f} MPa)"
            elif f_fric < service_load_N:
                a_stat = f"REJECTED (F_fric={f_fric/1e3:.1f} < P={service_load_N/1e3:.1f} kN)"
            else:
                a_stat = "PASSED"

            # Mode B check: Von Mises combined tension + shear on unthreaded shank Ad
            sigma_b = crit_bolt.tension_overload_N / th.Ad_mm2
            tau_b = crit_bolt.resultant_shear_overload_N / th.Ad_mm2
            vm_b = math.sqrt(sigma_b ** 2 + 3.0 * (tau_b ** 2))
            b_ok = vm_b <= pc.Sp_MPa
            b_stat = "PASSED" if b_ok else f"REJECTED (σ_e={vm_b:.0f} > Sp={pc.Sp_MPa:.0f} MPa)"

            evaluations.append(
                BracketCandidateEvaluation(
                    size_key=sk,
                    designation=th.designation,
                    grade_code=gc,
                    d_mm=th.d_mm,
                    At_mm2=th.At_mm2,
                    Ad_mm2=round(th.Ad_mm2, 2),
                    Sp_MPa=pc.Sp_MPa,
                    mode_a_passed=a_ok,
                    mode_a_status=a_stat,
                    mode_b_passed=b_ok,
                    mode_b_status=b_stat,
                    vm_stress_overload_MPa=round(vm_b, 1),
                    friction_reserve_N=round(f_fric, 1),
                )
            )

    # Mode A optimal in Class 9.8
    a_98 = [e for e in evaluations if e.mode_a_passed and e.grade_code == "9.8"]
    best_a = min(a_98, key=lambda e: e.d_mm)

    # Mode B optimal commercial ISO (prefer Class 8.8 or 10.9 since 9.8 caps at M16)
    b_pass = [e for e in evaluations if e.mode_b_passed and e.grade_code in ("8.8", "10.9")]
    best_b = min(b_pass, key=lambda e: (e.d_mm, e.Sp_MPa))

    return EccentricBracketResult(
        bolts=tuple(bolt_results),
        centroid_x_mm=round(xc, 2),
        centroid_y_mm=round(yc, 2),
        sum_r2_mm2=round(sum_r2, 1),
        service_load_N=service_load_N,
        design_factor_nd=design_factor_nd,
        overload_N=overload_N,
        arm_z_mm=arm_z_mm,
        eccentricity_x_mm=eccentricity_x_mm,
        torque_overload_Nmm=round(torque_Nmm, 1),
        critical_bolt_label=crit_bolt.label,
        mode_a_max_tension_N=round(f_max_tension, 1),
        mode_a_At_req_mm2=round(mode_a_At_req, 2),
        mode_a_recommended_size=best_a.size_key,
        mode_a_recommended_grade=best_a.grade_code,
        mode_a_friction_available_N=best_a.friction_reserve_N,
        mode_b_max_shear_N=crit_bolt.resultant_shear_overload_N,
        mode_b_eq_vm_force_N=crit_bolt.equivalent_vm_force_N,
        mode_b_A_req_mm2=round(mode_b_A_req, 2),
        mode_b_d_req_mm=round(mode_b_d_req, 2),
        mode_b_recommended_size=best_b.size_key,
        mode_b_recommended_grade=best_b.grade_code,
        evaluations=tuple(evaluations),
    )


def export_bracket_markdown_table(res: EccentricBracketResult) -> str:
    """Render comparative Mode A vs Mode B selection table in English-first Markdown."""
    lines = [
        "| ISO Thread | Class | $A_t$ (mm²) | $A_d$ (mm²) | $S_p$ (MPa) | $F_{\\text{fric}}$ (kN) | Mode A (Friction) | $\\sigma_e$ VM (MPa) | Mode B (Eccentric Shear) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :--- |",
    ]
    for ev in res.evaluations:
        if ev.grade_code not in ("5.8", "8.8", "9.8", "10.9"):
            continue
        lines.append(
            f"| **{ev.designation}** | {ev.grade_code} | {ev.At_mm2:.1f} | {ev.Ad_mm2:.1f} | {ev.Sp_MPa:.0f} | "
            f"{ev.friction_reserve_N/1e3:.1f} | {ev.mode_a_status} | {ev.vm_stress_overload_MPa:.1f} | {ev.mode_b_status} |"
        )
    return "\n".join(lines)


def export_bracket_latex_table(res: EccentricBracketResult) -> str:
    """Render NOM-008-SE-2021 compliant English-first LaTeX table comparing Mode A vs Mode B."""
    rows = [ev for ev in res.evaluations if ev.grade_code in ("8.8", "9.8", "10.9")]
    lines = [
        "% Auto-generated by bolted-joint-design-engine (SI / NOM-008-SE-2021)",
        "\\begin{table}[htbp]",
        "  \\centering",
        "  \\caption{ISO fastener selection for eccentric wall bracket: Mode A (friction) vs. Mode B (eccentric shear + von Mises)}",
        "  \\label{tab:bracket_selection_case02}",
        "  \\begin{tabular}{l c S[table-format=3.1] S[table-format=3.1] S[table-format=3.1] l S[table-format=4.1] l}",
        "    \\toprule",
        "    {Thread} & {Class} & {$A_t$ (\\si{\\milli\\meter\\squared})} & {$S_p$ (\\si{\\mega\\pascal})} & {$F_{\\text{fric}}$ (\\si{\\kilo\\newton})} & {Mode A} & {$\\sigma_e$ (\\si{\\mega\\pascal})} & {Mode B} \\\\",
        "    \\midrule",
    ]
    for ev in rows:
        desig = ev.designation.replace("x", " $\\times$ ")
        ma = "\\textbf{Optimal}" if (ev.size_key == res.mode_a_recommended_size and ev.grade_code == res.mode_a_recommended_grade) else ("Passed" if ev.mode_a_passed else "Rejected")
        mb = "\\textbf{Optimal}" if (ev.size_key == res.mode_b_recommended_size and ev.grade_code == res.mode_b_recommended_grade) else ("Passed" if ev.mode_b_passed else "Rejected")
        lines.append(
            f"    {desig} & {ev.grade_code} & {ev.At_mm2:.1f} & {ev.Sp_MPa:.0f} & "
            f"{ev.friction_reserve_N/1e3:.1f} & {ma} & {ev.vm_stress_overload_MPa:.1f} & {mb} \\\\"
        )
    lines.extend([
        "    \\bottomrule",
        "  \\end{tabular}",
        "\\end{table}",
    ])
    return "\n".join(lines)
