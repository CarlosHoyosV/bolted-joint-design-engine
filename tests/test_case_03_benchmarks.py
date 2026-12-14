"""Automated benchmark tests for Case 03 (Fatigue-Loaded Multi-Material Pressure Flange)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bolt_engine.solvers import solve_fatigue_flange_study


class TestCase03Benchmarks(unittest.TestCase):
    """Verify Case 03 analytical fatigue benchmarks, gasket collapse, and 3-level FEA trends."""

    def test_analytical_fatigue_and_selection_benchmarks(self) -> None:
        study = solve_fatigue_flange_study()
        self.assertAlmostEqual(study.bolt_load_P_max_N / 1e3, 14.137, delta=0.02)
        self.assertEqual(study.selection.recommended.size_key, "M12")
        self.assertEqual(study.selection.recommended.grade_code, "8.8")

        base = study.baseline_metal
        self.assertAlmostEqual(base.C_effective, 0.2312, delta=0.002)
        self.assertAlmostEqual(base.nf_goodman, 2.64, delta=0.05)
        self.assertAlmostEqual(base.nf_gerber, 3.97, delta=0.05)
        self.assertAlmostEqual(base.nf_asme_elliptic, 3.40, delta=0.05)
        self.assertAlmostEqual(base.np_langer, 1.23, delta=0.03)
        self.assertAlmostEqual(base.n0_separation, 3.49, delta=0.05)

        # Verify smaller Class 8.8 bolts are rejected
        m8_88 = next(e for e in study.selection.evaluations if e.size_key == "M8" and e.grade_code == "8.8")
        m10_88 = next(e for e in study.selection.evaluations if e.size_key == "M10" and e.grade_code == "8.8")
        self.assertFalse(m8_88.passed)
        self.assertFalse(m10_88.passed)

        # Verify gasket collapse & preload shielding physics
        self.assertGreater(study.soft_gasket.C_effective, 0.55)
        self.assertLess(study.soft_gasket.nf_goodman, 1.15)
        self.assertGreater(base.nf_goodman, study.unpreloaded.nf_goodman)

    def test_case_03_outputs_and_3level_fea_trends(self) -> None:
        out_dir = REPO_ROOT / "cases" / "03_fatigue_pressure_flange" / "outputs"
        required = [
            "metrics.json",
            "fea_metrics.json",
            "selection_table.md",
            "selection_table.tex",
            "goodman_diagram.svg",
            "flange_section_view.svg",
            "preload_fatigue_sweep.svg",
            "pressure_flange_assembly.FCStd",
            "pressure_flange_assembly.step",
            "pressure_flange_assembly.dxf",
            "pressure_flange_assembly.stl",
        ]
        for fname in required:
            fpath = out_dir / fname
            self.assertTrue(fpath.is_file(), f"Missing output artifact: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty output artifact: {fpath}")

        metrics = json.loads((out_dir / "metrics.json").read_text(encoding="utf-8"))
        fea = json.loads((out_dir / "fea_metrics.json").read_text(encoding="utf-8"))

        # Level 2 multi-material km within 12% of analytical Rotscher km
        km_ana = metrics["baseline_metal_to_metal"]["km_MN_m"]
        km_fea = fea["fea_level2_elastic"]["km_MN_m"]
        self.assertLess(abs(km_fea - km_ana) / km_ana, 0.12)

        # Level 3A vs 3B physics: soft gasket jumps sigma_a & C_nl and drops nf_goodman
        l3a = fea["fea_level3a_metal_to_metal"]
        l3b = fea["fea_level3b_soft_gasket"]
        self.assertGreater(l3b["sigma_a_MPa"], l3a["sigma_a_MPa"])
        self.assertGreater(l3b["C_nonlinear"], l3a["C_nonlinear"])
        self.assertGreater(l3a["nf_goodman_fea"], l3b["nf_goodman_fea"])


if __name__ == "__main__":
    unittest.main()
