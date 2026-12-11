"""Pilot Case 01: Axial-loaded through-bolt joint (Juvinall 10.2D + Shigley Ch. 8 stiffness).

Runs:
1. Analytical axial joint solver (SI / NOM-008-SE-2021)
2. Full ISO 261/262 (M6-M24) x ISO 898-1 (4.6-12.9) comparative selector
3. Dual-output vector diagrams (SVG + LaTeX/TikZ -> PDF)
4. Markdown & LaTeX (booktabs + siunitx) selection tables + metrics.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CASE_DIR.parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bolt_engine.diagrams import (
    generate_joint_load_curve_svg,
    generate_pressure_cone_diagrams,
    generate_section_view_diagrams,
)
from bolt_engine.selector import evaluate_iso_matrix, export_latex_table, export_markdown_table
from bolt_engine.solvers import JointLayer
from bolt_engine.standards import get_material


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Pilot Case 01 analytical solver & diagrams.")
    parser.add_argument("--skip-pdf", action="store_true", help="Skip pdflatex compilation step.")
    args = parser.parse_args()

    out_dir = CASE_DIR / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    steel = get_material("AISI_1020_STEEL")
    # Two clamped 16 mm AISI 1020 steel plates + two 2 mm ISO 7089 washers (grip l = 36 mm)
    plate_layers = [
        JointLayer("Upper Housing Flange (AISI 1020)", 16.0, steel.E_MPa, steel.key),
        JointLayer("Lower Support Base (AISI 1020)", 16.0, steel.E_MPa, steel.key),
    ]

    total_load_N = 9000.0
    num_bolts = 2
    load_per_bolt_N = total_load_N / num_bolts  # 4,500 N/bolt
    design_factor_nd = 4.0

    summary = evaluate_iso_matrix(
        plate_layers=plate_layers,
        service_load_P_N=load_per_bolt_N,
        design_factor_nd=design_factor_nd,
        n_0_min=1.5,
        preload_ratio_Ki=0.90,
        torque_K=0.20,
        preferred_grade="5.8",
        top_washer=True,
        bottom_washer=True,
    )
    rec = summary.recommended.result

    # Export comparative tables (Markdown + LaTeX siunitx)
    md_table = export_markdown_table(summary, subset_grades=("4.6", "5.8", "8.8", "10.9"))
    tex_table = export_latex_table(summary, grade_filter="5.8")
    (out_dir / "selection_table.md").write_text(md_table + "\n", encoding="utf-8")
    (out_dir / "selection_table.tex").write_text(tex_table + "\n", encoding="utf-8")

    # Generate SVG + LaTeX/TikZ -> PDF diagrams
    sec_files = generate_section_view_diagrams(rec, out_dir, compile_pdf=not args.skip_pdf)
    cone_files = generate_pressure_cone_diagrams(rec, out_dir, compile_pdf=not args.skip_pdf)

    # Preserve existing CAD/FEA telemetry if already generated
    metrics_path = out_dir / "metrics.json"
    existing = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.is_file() else {}

    nl_path = out_dir / "fea_nonlinear_metrics.json"
    if nl_path.is_file():
        nl_info = json.loads(nl_path.read_text(encoding="utf-8"))
        generate_joint_load_curve_svg(
            Fi_N=rec.preload_Fi_N,
            C_analytical=rec.stiffness_constant_C,
            curve_points=nl_info["load_separation_curve"],
            out_path=out_dir / "joint_load_curve.svg",
        )

    metrics = {
        **existing,
        "case": "01_axial_pillow_block",
        "units": "SI / NOM-008-SE-2021",
        "inputs": {
            "total_static_load_N": total_load_N,
            "num_bolts": num_bolts,
            "load_per_bolt_P_N": load_per_bolt_N,
            "design_factor_nd": design_factor_nd,
            "preload_ratio_Ki": rec.preload_ratio_Ki,
            "torque_K": rec.torque_K,
            "plates": [{"name": p.name, "thickness_mm": p.thickness_mm, "E_MPa": p.E_MPa} for p in plate_layers],
        },
        "recommended_fastener": {
            "designation": rec.thread.designation,
            "property_class": rec.prop_class.code,
            "length_L_mm": rec.bolt_L_mm,
            "grip_l_mm": rec.grip_l_mm,
            "thread_LT_mm": rec.thread_LT_mm,
            "unthreaded_ld_mm": rec.unthreaded_ld_mm,
            "threaded_lt_mm": rec.threaded_lt_mm,
            "At_mm2": rec.thread.At_mm2,
            "At_req_mm2": round(rec.At_req_mm2, 2),
            "Sp_MPa": rec.prop_class.Sp_MPa,
            "assembly_mass_g": rec.assembly_mass_g,
        },
        "analytical_results": {
            "kb_N_mm": round(rec.kb_N_mm, 2),
            "kb_MN_m": round(rec.kb_N_mm / 1e3, 3),
            "km_rotscher_N_mm": round(rec.km_N_mm, 2),
            "km_rotscher_MN_m": round(rec.km_N_mm / 1e3, 3),
            "km_juvinall_N_mm": round(rec.km_juvinall_N_mm, 2),
            "km_juvinall_MN_m": round(rec.km_juvinall_N_mm / 1e3, 3),
            "stiffness_constant_C": round(rec.stiffness_constant_C, 5),
            "preload_Fi_N": round(rec.preload_Fi_N, 1),
            "torque_T_Nm": round(rec.torque_T_Nm, 2),
            "bolt_load_Fb_N": round(rec.bolt_load_Fb_N, 1),
            "member_load_Fm_N": round(rec.member_load_Fm_N, 1),
            "n_static_area": round(rec.n_static_area, 3),
            "n_p": round(rec.n_p, 3),
            "n_L": round(rec.n_L, 3),
            "n_0": round(rec.n_0, 3),
            "bolt_stress_service_MPa": round(rec.bolt_stress_service_MPa, 2),
            "bolt_stress_overload_MPa": round(rec.bolt_stress_overload_MPa, 2),
        },
        "selector_summary": {
            "total_evaluated": summary.total_evaluated,
            "total_passed": summary.total_passed,
            "total_rejected": summary.total_rejected,
        },
        "diagrams": {
            "section_view": sec_files,
            "pressure_cone": cone_files,
        },
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
