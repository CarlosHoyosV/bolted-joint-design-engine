"""Case 03: Fatigue-Loaded Pressure-Cylinder Head Flange (Juvinall 10.3 & Shigley 8-4 / 8-5).

Runs:
1. Analytical multi-material Rotscher stiffness & fatigue solver (Goodman, Gerber, ASME, Langer)
2. Comparative ISO 261/262 x ISO 898-1 matrix selection + Markdown & LaTeX (siunitx) tables
3. Soft compressed-fiber gasket & unpreloaded comparison + Ki preload sensitivity sweep
4. Original CIELAB-verified SVG diagrams (goodman_diagram.svg, flange_section_view.svg, preload_fatigue_sweep.svg)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CASE_DIR.parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bolt_engine.diagrams import (
    generate_flange_section_svg,
    generate_goodman_diagram_svg,
    generate_preload_sweep_svg,
)
from bolt_engine.solvers import (
    FatigueBoltResult,
    export_fatigue_latex_table,
    export_fatigue_markdown_table,
    solve_fatigue_flange_study,
)


def _serialize_fatigue_result(res: FatigueBoltResult) -> dict:
    ax = res.axial
    return {
        "label": res.label,
        "designation": ax.thread.designation,
        "grade": ax.prop_class.code,
        "grip_l_mm": ax.grip_l_mm,
        "bolt_L_mm": ax.bolt_L_mm,
        "kb_MN_m": round(ax.kb_N_mm / 1e3, 4),
        "km_MN_m": round(ax.km_N_mm / 1e3, 4),
        "C_effective": round(res.C_effective, 5),
        "preload_Fi_N": round(ax.preload_Fi_N, 2),
        "torque_T_Nm": round(ax.torque_T_Nm, 2),
        "sigma_i_MPa": round(res.sigma_i_MPa, 2),
        "sigma_a_MPa": round(res.sigma_a_MPa, 2),
        "sigma_m_MPa": round(res.sigma_m_MPa, 2),
        "sigma_max_MPa": round(res.sigma_max_MPa, 2),
        "nf_goodman": round(res.nf_goodman, 3),
        "nf_gerber": round(res.nf_gerber, 3),
        "nf_asme_elliptic": round(res.nf_asme_elliptic, 3),
        "np_langer": round(res.np_langer, 3),
        "n0_separation": round(res.n0_separation, 3),
    }


def main() -> None:
    out_dir = CASE_DIR / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    study = solve_fatigue_flange_study(
        bore_Di_mm=120.0,
        wall_thickness_mm=12.0,
        bolt_circle_Dbc_mm=176.0,
        flange_od_Do_mm=216.0,
        num_bolts=8,
        pressure_max_MPa=10.0,
        pressure_min_MPa=0.0,
        cover_thickness_mm=20.0,
        flange_thickness_mm=20.0,
        gasket_thickness_mm=2.0,
        preload_ratio_Ki=0.75,
    )

    md_table = export_fatigue_markdown_table(study.selection)
    tex_table = export_fatigue_latex_table(study.selection)
    (out_dir / "selection_table.md").write_text(md_table + "\n", encoding="utf-8")
    (out_dir / "selection_table.tex").write_text(tex_table + "\n", encoding="utf-8")

    goodman_svg = generate_goodman_diagram_svg(study, out_dir / "goodman_diagram.svg")
    section_svg = generate_flange_section_svg(study, out_dir / "flange_section_view.svg")
    sweep_svg = generate_preload_sweep_svg(study, out_dir / "preload_fatigue_sweep.svg")

    metrics = {
        "case": "03_fatigue_pressure_flange",
        "units": "SI / NOM-008-SE-2021",
        "inputs": {
            "bore_Di_mm": study.bore_Di_mm,
            "wall_thickness_mm": study.wall_thickness_mm,
            "bolt_circle_Dbc_mm": study.bolt_circle_Dbc_mm,
            "flange_od_Do_mm": study.flange_od_Do_mm,
            "num_bolts": study.num_bolts,
            "pressure_min_MPa": study.pressure_min_MPa,
            "pressure_max_MPa": study.pressure_max_MPa,
            "total_load_P_max_N": round(study.total_load_P_max_N, 2),
            "bolt_load_P_max_N": round(study.bolt_load_P_max_N, 2),
        },
        "selection_summary": {
            "total_evaluated": study.selection.total_evaluated,
            "total_passed": study.selection.total_passed,
            "total_rejected": study.selection.total_rejected,
            "recommended_size": study.selection.recommended.size_key,
            "recommended_grade": study.selection.recommended.grade_code,
        },
        "baseline_metal_to_metal": _serialize_fatigue_result(study.baseline_metal),
        "soft_gasket_comparison": _serialize_fatigue_result(study.soft_gasket),
        "unpreloaded_comparison": _serialize_fatigue_result(study.unpreloaded),
        "preload_sweep": [
            {
                "Ki": p.Ki,
                "preload_Fi_N": round(p.preload_Fi_N, 2),
                "sigma_a_MPa": round(p.sigma_a_MPa, 2),
                "sigma_m_MPa": round(p.sigma_m_MPa, 2),
                "nf_goodman": round(p.nf_goodman, 3),
                "np_langer": round(p.np_langer, 3),
                "n0_separation": round(p.n0_separation, 3),
                "separates": p.separates,
            }
            for p in study.preload_sweep
        ],
        "diagrams": {
            "goodman_diagram": goodman_svg,
            "flange_section_view": section_svg,
            "preload_fatigue_sweep": sweep_svg,
        },
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
