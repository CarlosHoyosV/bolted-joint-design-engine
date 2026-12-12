"""Automated benchmark tests for Case 02 (Juvinall 10.4 & 10.5 eccentric wall bracket)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bolt_engine.solvers import BoltPosition, solve_eccentric_bracket


class TestCase02Benchmarks(unittest.TestCase):
    """Verify Juvinall 10.4 & 10.5 analytical benchmarks and 3-level FEA outputs."""

    def setUp(self) -> None:
        self.bolts = [
            BoltPosition("E", 0.0, 100.0),
            BoltPosition("D_L", -150.0, 400.0),
            BoltPosition("D_R", 150.0, 400.0),
        ]

    def test_juvinall_10_4_and_10_5_numerical_benchmarks(self) -> None:
        """Validate Mode A (10.4) and Mode B (10.5) exact analytical benchmarks."""
        res = solve_eccentric_bracket(
            bolts=self.bolts,
            service_load_N=24000.0,
            design_factor_nd=6.0,
            arm_z_mm=500.0,
            eccentricity_x_mm=150.0,
            pivot_y_mm=0.0,
            friction_mu=0.40,
            retained_preload_ratio=0.55,
            target_Sp_MPa=650.0,
        )
        # Mode A (10.4)
        self.assertAlmostEqual(res.mode_a_max_tension_N / 1e3, 87.27, delta=0.1)
        self.assertAlmostEqual(res.mode_a_At_req_mm2, 134.27, delta=0.2)
        self.assertEqual(res.mode_a_recommended_size, "M16")
        self.assertEqual(res.mode_a_recommended_grade, "9.8")
        self.assertGreater(res.mode_a_friction_available_N, 65000.0)

        # Mode B (10.5)
        self.assertEqual(res.critical_bolt_label, "D_R")
        dr = next(b for b in res.bolts if b.label == "D_R")
        self.assertAlmostEqual(dr.r_mm, 180.28, delta=0.1)
        self.assertAlmostEqual(dr.secondary_shear_mag_N / 1e3, 37.09, delta=0.1)
        self.assertAlmostEqual(res.mode_b_max_shear_N / 1e3, 81.50, delta=0.1)
        self.assertAlmostEqual(res.mode_b_d_req_mm, 18.03, delta=0.05)

    def test_case_02_outputs_and_3level_fea_trends(self) -> None:
        """Verify all Case 02 deliverables exist and FEA captures friction-vs-slip physics."""
        out_dir = REPO_ROOT / "cases" / "02_wall_bracket_eccentric" / "outputs"
        required = [
            "metrics.json",
            "fea_metrics.json",
            "selection_table.md",
            "selection_table.tex",
            "bracket_fbd_section.svg",
            "eccentric_shear_vectors.svg",
            "wall_bracket_assembly.FCStd",
            "wall_bracket_assembly.step",
            "wall_bracket_assembly.dxf",
            "wall_bracket_assembly.stl",
        ]
        for fname in required:
            fpath = out_dir / fname
            self.assertTrue(fpath.is_file(), f"Missing output artifact: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty output artifact: {fpath}")

        fea = json.loads((out_dir / "fea_metrics.json").read_text(encoding="utf-8"))
        l2 = fea["fea_level2_elastic"]
        l3_fric = fea["fea_level3_contact_mu_040"]
        l3_slip = fea["fea_level3_contact_mu_001"]

        # Critical bolt D_R has highest stress in all FEA levels
        self.assertGreater(l2["bolt_vm_mean_MPa"]["D_R"], l2["bolt_vm_mean_MPa"]["D_L"])
        self.assertGreater(l3_slip["bolt_vm_mean_MPa"]["D_R"], l3_fric["bolt_vm_mean_MPa"]["D_R"])
        self.assertGreater(l3_slip["bracket_tip_deflection_mm"], l3_fric["bracket_tip_deflection_mm"])


if __name__ == "__main__":
    unittest.main()
