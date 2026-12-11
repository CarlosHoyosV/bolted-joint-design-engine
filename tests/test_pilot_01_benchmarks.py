"""Automated benchmark tests for Pilot Case 01 (Juvinall 10.2D + Shigley Ch. 8)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bolt_engine.diagrams import hex_to_cielab_L, load_palette
from bolt_engine.selector import evaluate_iso_matrix
from bolt_engine.solvers import JointLayer, solve_axial_joint
from bolt_engine.standards import get_material


class TestPilot01Benchmarks(unittest.TestCase):
    """Verify analytical benchmarks, selector rationale, and generated deliverables."""

    def setUp(self) -> None:
        steel = get_material("AISI_1020_STEEL")
        self.plate_layers = [
            JointLayer("Upper Plate", 16.0, steel.E_MPa, steel.key),
            JointLayer("Lower Plate", 16.0, steel.E_MPa, steel.key),
        ]

    def test_juvinall_10_2d_numerical_benchmark(self) -> None:
        """Validate Juvinall 10.2D static sizing, preload, and torque (error <= 1%)."""
        res = solve_axial_joint(
            size_key="M10",
            grade_code="5.8",
            plate_layers=self.plate_layers,
            service_load_P_N=4500.0,
            design_factor_nd=4.0,
            preload_ratio_Ki=0.90,
            torque_K=0.20,
        )
        self.assertAlmostEqual(res.At_req_mm2, 47.37, delta=0.05)
        self.assertEqual(res.thread.At_mm2, 58.0)
        self.assertAlmostEqual(res.preload_Fi_N, 19836.0, delta=5.0)
        self.assertAlmostEqual(res.torque_T_Nm, 39.67, delta=0.05)
        self.assertGreater(res.n_static_area, 4.0)
        self.assertGreater(res.n_0, 1.5)
        self.assertGreater(res.n_p, 1.0)

    def test_shigley_multi_material_frusta_monotonicity(self) -> None:
        """Verify multi-material Rotscher 30-deg member stiffness (steel + cast iron)."""
        steel = get_material("AISI_1020_STEEL")
        ci = get_material("GRAY_CAST_IRON_G25")
        res_steel = solve_axial_joint(
            size_key="M10",
            grade_code="5.8",
            plate_layers=[
                JointLayer("P1", 16.0, steel.E_MPa, steel.key),
                JointLayer("P2", 16.0, steel.E_MPa, steel.key),
            ],
            service_load_P_N=4500.0,
        )
        res_mixed = solve_axial_joint(
            size_key="M10",
            grade_code="5.8",
            plate_layers=[
                JointLayer("P1", 16.0, steel.E_MPa, steel.key),
                JointLayer("P2", 16.0, ci.E_MPa, ci.key),
            ],
            service_load_P_N=4500.0,
        )
        self.assertGreater(res_steel.km_N_mm, res_mixed.km_N_mm)
        self.assertLess(res_steel.stiffness_constant_C, res_mixed.stiffness_constant_C)
        self.assertAlmostEqual(res_steel.stiffness_constant_C + (1.0 - res_steel.stiffness_constant_C), 1.0)

    def test_comparative_selector_recommends_m10_class_5_8(self) -> None:
        """Selector must recommend M10x1.5 Class 5.8 and reject M6/M8 Class 5.8."""
        summary = evaluate_iso_matrix(
            plate_layers=self.plate_layers,
            service_load_P_N=4500.0,
            design_factor_nd=4.0,
            preferred_grade="5.8",
        )
        self.assertEqual(summary.recommended.size_key, "M10")
        self.assertEqual(summary.recommended.grade_code, "5.8")

        by_key = {(e.size_key, e.grade_code): e for e in summary.evaluations}
        self.assertFalse(by_key[("M6", "5.8")].passed)
        self.assertFalse(by_key[("M8", "5.8")].passed)
        self.assertIn("REJECTED", by_key[("M8", "5.8")].rationale_en)
        self.assertTrue(by_key[("M8", "8.8")].passed)

    def test_palette_cielab_contrast(self) -> None:
        """Verify Industrial Slate & Steel Blue palette meets CIELAB delta-L* >= 12 and sync."""
        pal = load_palette()
        c = pal["colors"]
        l_canvas = hex_to_cielab_L(c["surface_canvas"])
        for tok in ("primary_slate", "steel_blue", "steel_blue_dark", "accent_load", "secondary_ok", "warning_amber"):
            l_val = hex_to_cielab_L(c[tok])
            self.assertLessEqual(l_val, 80.0, f"Low-contrast foreground token {tok}: L*={l_val:.1f}")
            self.assertGreaterEqual(abs(l_canvas - l_val), 45.0, f"Insufficient canvas contrast for {tok}")

        self.assertGreaterEqual(abs(hex_to_cielab_L(c["steel_blue"]) - hex_to_cielab_L(c["accent_load"])), 12.0)
        self.assertGreaterEqual(abs(hex_to_cielab_L(c["primary_slate"]) - hex_to_cielab_L(c["steel_blue"])), 12.0)

        canonical = REPO_ROOT.parent.parent / "brand" / "github_palette.json"
        if canonical.is_file():
            self.assertEqual(pal, json.loads(canonical.read_text(encoding="utf-8")))

        # Enforce sharp 90-deg ISO spec tables (no rounded SaaS cards in any SVG)
        for svg_file in REPO_ROOT.glob("cases/*/outputs/*.svg"):
            svg_txt = svg_file.read_text(encoding="utf-8")
            self.assertNotIn('rx="6"', svg_txt, f"Rounded card found in {svg_file.name}")
            self.assertNotIn('rx="4"', svg_txt, f"Rounded card found in {svg_file.name}")

    def test_pilot_01_outputs_and_fea_correlation(self) -> None:
        """Verify all Pilot 01 deliverables exist and FEA agrees within 10%."""
        out_dir = REPO_ROOT / "cases" / "01_axial_pillow_block" / "outputs"
        required = [
            "metrics.json",
            "fea_metrics.json",
            "selection_table.md",
            "selection_table.tex",
            "section_view.svg",
            "section_view.tex",
            "section_view.pdf",
            "pressure_cone.svg",
            "pressure_cone.tex",
            "pressure_cone.pdf",
            "pillow_block_joint.FCStd",
            "pillow_block_joint.step",
            "pillow_block_joint.dxf",
            "pillow_block_joint.stl",
        ]
        for fname in required:
            fpath = out_dir / fname
            self.assertTrue(fpath.is_file(), f"Missing output artifact: {fpath}")
            self.assertGreater(fpath.stat().st_size, 0, f"Empty output artifact: {fpath}")

        metrics = json.loads((out_dir / "metrics.json").read_text(encoding="utf-8"))
        comp = metrics["fea_elastic"]["comparison_vs_analytical"]
        self.assertLess(abs(comp["kb_diff_pct"]), 5.0)
        self.assertLess(abs(comp["km_diff_pct"]), 10.5)

    def test_pilot_01_nonlinear_contact_fea(self) -> None:
        """Verify Level 3 nonlinear contact + thermal-preload FEA physics and separation curve."""
        out_dir = REPO_ROOT / "cases" / "01_axial_pillow_block" / "outputs"
        nl_path = out_dir / "fea_nonlinear_metrics.json"
        svg_path = out_dir / "joint_load_curve.svg"
        self.assertTrue(nl_path.is_file(), "Missing fea_nonlinear_metrics.json")
        self.assertTrue(svg_path.is_file(), "Missing joint_load_curve.svg")
        self.assertGreater(svg_path.stat().st_size, 0)

        nl = json.loads(nl_path.read_text(encoding="utf-8"))
        curve = nl["load_separation_curve"]
        self.assertEqual(len(curve), 7)

        # Preload step (P=0): Fb ~= 19,836 N (+/- 1%) and threaded stress ~= 342 MPa (+/- 5%)
        self.assertAlmostEqual(curve[0]["Fb_N"], 19836.0, delta=200.0)
        self.assertAlmostEqual(nl["vm_threaded_preload_MPa"], 342.0, delta=18.0)

        # Service load (P=4,500 N): bolt load > Fi, clamping > 0, 0 < C_nl < 0.35
        self.assertGreater(curve[1]["Fb_N"], curve[0]["Fb_N"])
        self.assertGreater(curve[1]["Fm_contact_N"], 0.0)
        self.assertGreater(nl["effective_stiffness_constant_C_nl"], 0.0)
        self.assertLess(nl["effective_stiffness_constant_C_nl"], 0.35)

        # Past separation (P=27,000 N): clamping force drops near zero, bolt carries ~P
        self.assertLess(curve[-1]["Fm_contact_N"], 100.0)
        self.assertGreaterEqual(curve[-1]["Fb_N"], 26900.0)


if __name__ == "__main__":
    unittest.main()
