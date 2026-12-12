"""Case 02: Eccentric Wall-Mounted Bracket (3-Bolt Group — Juvinall 10.4 & 10.5).

Runs:
1. Analytical solver for Mode A (friction-carried shear) & Mode B (eccentric shear + Von Mises)
2. Comparative ISO 261/262 x ISO 898-1 selector + Markdown & LaTeX (siunitx) tables
3. Original SVG diagrams (bracket_fbd_section.svg & eccentric_shear_vectors.svg)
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

from bolt_engine.diagrams import generate_bracket_fbd_svg, generate_eccentric_shear_vectors_svg
from bolt_engine.solvers import (
    BoltPosition,
    export_bracket_latex_table,
    export_bracket_markdown_table,
    solve_eccentric_bracket,
)


def main() -> None:
    out_dir = CASE_DIR / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    bolts = [
        BoltPosition("E", 0.0, 100.0),
        BoltPosition("D_L", -150.0, 400.0),
        BoltPosition("D_R", 150.0, 400.0),
    ]

    res = solve_eccentric_bracket(
        bolts=bolts,
        service_load_N=24000.0,
        design_factor_nd=6.0,
        arm_z_mm=500.0,
        eccentricity_x_mm=150.0,
        pivot_y_mm=0.0,
        friction_mu=0.40,
        retained_preload_ratio=0.55,
        target_Sp_MPa=650.0,
    )

    md_table = export_bracket_markdown_table(res)
    tex_table = export_bracket_latex_table(res)
    (out_dir / "selection_table.md").write_text(md_table + "\n", encoding="utf-8")
    (out_dir / "selection_table.tex").write_text(tex_table + "\n", encoding="utf-8")

    fbd_svg = generate_bracket_fbd_svg(res, out_dir / "bracket_fbd_section.svg")
    vec_svg = generate_eccentric_shear_vectors_svg(res, out_dir / "eccentric_shear_vectors.svg")

    metrics_path = out_dir / "metrics.json"
    existing = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.is_file() else {}

    metrics = {
        **existing,
        "case": "02_wall_bracket_eccentric",
        "units": "SI / NOM-008-SE-2021",
        "inputs": {
            "service_load_N": res.service_load_N,
            "design_factor_nd": res.design_factor_nd,
            "overload_N": res.overload_N,
            "arm_z_mm": res.arm_z_mm,
            "eccentricity_x_mm": res.eccentricity_x_mm,
            "friction_mu": 0.40,
            "target_Sp_MPa": 650.0,
        },
        "analytical_mode_a_friction": {
            "FD_overload_N": res.mode_a_max_tension_N,
            "At_req_mm2": res.mode_a_At_req_mm2,
            "recommended_size": res.mode_a_recommended_size,
            "recommended_grade": res.mode_a_recommended_grade,
            "friction_available_N": res.mode_a_friction_available_N,
        },
        "analytical_mode_b_eccentric_vm": {
            "centroid_mm": [res.centroid_x_mm, res.centroid_y_mm],
            "sum_r2_mm2": res.sum_r2_mm2,
            "critical_bolt": res.critical_bolt_label,
            "V_critical_overload_N": res.mode_b_max_shear_N,
            "F_eq_vm_overload_N": res.mode_b_eq_vm_force_N,
            "A_req_mm2": res.mode_b_A_req_mm2,
            "d_req_mm": res.mode_b_d_req_mm,
            "recommended_commercial_size": res.mode_b_recommended_size,
            "recommended_commercial_grade": res.mode_b_recommended_grade,
        },
        "bolt_breakdown": [
            {
                "label": b.label,
                "r_mm": b.r_mm,
                "tension_overload_N": b.tension_overload_N,
                "tension_service_N": b.tension_service_N,
                "secondary_shear_mag_N": b.secondary_shear_mag_N,
                "resultant_shear_overload_N": b.resultant_shear_overload_N,
                "resultant_shear_service_N": b.resultant_shear_service_N,
                "equivalent_vm_force_N": b.equivalent_vm_force_N,
            }
            for b in res.bolts
        ],
        "diagrams": {
            "fbd_section": fbd_svg,
            "eccentric_shear_vectors": vec_svg,
        },
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
