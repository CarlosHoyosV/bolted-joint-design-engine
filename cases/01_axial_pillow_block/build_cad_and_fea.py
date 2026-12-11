"""Pilot Case 01: Parametric 3D CAD Assembly (FreeCAD 26.3) + Level 1 Elastic FEA (CalculiX).

Run with FreeCAD 26.3 Python:
    "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" cases/01_axial_pillow_block/build_cad_and_fea.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

FREECAD_BIN = Path(os.environ.get("FREECAD_BIN_DIR", r"C:\Program Files\FreeCAD 26.3\bin"))
if str(FREECAD_BIN) not in sys.path:
    sys.path.insert(0, str(FREECAD_BIN))
for sub in ("lib", "Mod"):
    p = FREECAD_BIN.parent / sub
    if p.is_dir() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

import FreeCAD as App  # type: ignore
import Mesh  # type: ignore
import MeshPart  # type: ignore
import Part  # type: ignore

# Re-import stdlib modules after FreeCAD init (FreeCAD 26.3 init can reset __main__ globals)
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

FREECAD_BIN = Path(os.environ.get("FREECAD_BIN_DIR", r"C:\Program Files\FreeCAD 26.3\bin"))
CASE_DIR = Path(__file__).resolve().parent
OUT_DIR = CASE_DIR / "outputs"


def make_hex_prism(across_flats: float, height: float, center_xy: tuple[float, float], z0: float) -> Part.Shape:
    """Create a regular hexagonal prism extruded along +Z."""
    r_circum = across_flats / math.sqrt(3.0)
    cx, cy = center_xy
    pts = []
    for i in range(6):
        ang = math.radians(60.0 * i)
        pts.append(App.Vector(cx + r_circum * math.cos(ang), cy + r_circum * math.sin(ang), z0))
    pts.append(pts[0])
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    return face.extrude(App.Vector(0.0, 0.0, height))


def make_washer(od: float, id_hole: float, thick: float, center_xy: tuple[float, float], z0: float) -> Part.Shape:
    """Create an annular plain washer."""
    cx, cy = center_xy
    outer = Part.makeCylinder(od / 2.0, thick, App.Vector(cx, cy, z0))
    inner = Part.makeCylinder(id_hole / 2.0, thick + 0.4, App.Vector(cx, cy, z0 - 0.2))
    return outer.cut(inner)


def build_cad_assembly() -> dict:
    """Build 2-bolt pillow-block axial joint assembly and export .FCStd/.STEP/.DXF/.STL."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = App.newDocument("AxialPillowBlockJoint")

    plate_len = 130.0
    plate_w = 60.0
    t_plate = 16.0
    t_washer = 2.0
    od_washer = 20.0
    d_hole = 11.0
    bolt_x_positions = (-35.0, 35.0)

    d_bolt = 10.0
    At_mm2 = 58.0
    dt_eq = math.sqrt(4.0 * At_mm2 / math.pi)  # 8.5935 mm
    L_bolt = 50.0
    ld_mm = 24.0
    s_hex = 16.0
    k_head = 6.4
    H_nut = 8.4

    # 1. Lower Support Base (z = 0..16) & Upper Housing Flange (z = 16..32)
    def make_drilled_plate(z0: float) -> Part.Shape:
        plate = Part.makeBox(plate_len, plate_w, t_plate, App.Vector(-plate_len / 2.0, -plate_w / 2.0, z0))
        for bx in bolt_x_positions:
            hole = Part.makeCylinder(d_hole / 2.0, t_plate + 2.0, App.Vector(bx, 0.0, z0 - 1.0))
            plate = plate.cut(hole)
        return plate

    lower_obj = doc.addObject("Part::Feature", "Lower_Support_Base")
    lower_obj.Shape = make_drilled_plate(0.0)

    upper_obj = doc.addObject("Part::Feature", "Upper_Housing_Flange")
    upper_obj.Shape = make_drilled_plate(t_plate)

    # 2. Washers, M10x1.5x50 Hex Bolts, and ISO 4032 Nuts
    for idx, bx in enumerate(bolt_x_positions, start=1):
        # Bottom washer (z = -2..0) & Top washer (z = 32..34)
        w_bot = doc.addObject("Part::Feature", f"Washer_Bottom_{idx}")
        w_bot.Shape = make_washer(od_washer, d_hole, t_washer, (bx, 0.0), -t_washer)

        w_top = doc.addObject("Part::Feature", f"Washer_Top_{idx}")
        w_top.Shape = make_washer(od_washer, d_hole, t_washer, (bx, 0.0), 2.0 * t_plate)

        # Bolt: head sits at z = 34..40.4, shank extends downward from z = 34 to z = -16
        head = make_hex_prism(s_hex, k_head, (bx, 0.0), 2.0 * t_plate + t_washer)
        unthreaded = Part.makeCylinder(
            d_bolt / 2.0, ld_mm, App.Vector(bx, 0.0, 2.0 * t_plate + t_washer - ld_mm)
        )
        threaded = Part.makeCylinder(
            dt_eq / 2.0, L_bolt - ld_mm, App.Vector(bx, 0.0, 2.0 * t_plate + t_washer - L_bolt)
        )
        bolt_shape = head.multiFuse([unthreaded, threaded]).removeSplitter()
        bolt_obj = doc.addObject("Part::Feature", f"Bolt_M10x50_{idx}")
        bolt_obj.Shape = bolt_shape

        # Nut: sits below bottom washer (z = -10.4..-2.0)
        nut_hex = make_hex_prism(s_hex, H_nut, (bx, 0.0), -t_washer - H_nut)
        nut_bore = Part.makeCylinder(dt_eq / 2.0, H_nut + 1.0, App.Vector(bx, 0.0, -t_washer - H_nut - 0.5))
        nut_obj = doc.addObject("Part::Feature", f"Nut_M10_{idx}")
        nut_obj.Shape = nut_hex.cut(nut_bore)

    doc.recompute()

    fcstd_path = OUT_DIR / "pillow_block_joint.FCStd"
    step_path = OUT_DIR / "pillow_block_joint.step"
    stl_path = OUT_DIR / "pillow_block_joint.stl"
    dxf_path = OUT_DIR / "pillow_block_joint.dxf"

    doc.saveAs(str(fcstd_path))

    export_objs = [obj for obj in doc.Objects if hasattr(obj, "Shape") and not obj.Shape.isNull()]
    solids = [s for obj in export_objs for s in obj.Shape.Solids]
    compound = Part.makeCompound(solids)

    Part.export(export_objs, str(step_path))

    mesh = MeshPart.meshFromShape(
        Shape=compound, LinearDeflection=0.15, AngularDeflection=0.3, Relative=False
    )
    mesh.write(str(stl_path))

    dxf_exported = False
    try:
        import importDXF  # type: ignore

        importDXF.export(export_objs, str(dxf_path))
        dxf_exported = dxf_path.is_file() and dxf_path.stat().st_size > 0
    except Exception:
        dxf_exported = False

    vol_mm3 = float(compound.Volume)
    mass_kg = (vol_mm3 * 1e-9) * 7850.0
    bb = compound.BoundBox

    App.closeDocument(doc.Name)

    return {
        "fcstd": fcstd_path.name,
        "step": step_path.name,
        "stl": stl_path.name,
        "dxf": dxf_path.name if dxf_exported else None,
        "solid_count": len(solids),
        "stl_facets": int(mesh.CountFacets),
        "total_volume_cm3": round(vol_mm3 / 1000.0, 2),
        "total_mass_kg": round(mass_kg, 3),
        "bounding_box_mm": {
            "x": round(bb.XLength, 1),
            "y": round(bb.YLength, 1),
            "z": round(bb.ZLength, 1),
        },
    }


def _mesh_and_parse_gmsh(shape: Part.Shape, lc_min: float, lc_max: float) -> tuple[dict[int, tuple[float, float, float]], list[str]]:
    """Mesh a Part.Shape with Gmsh (C3D10) and return nodes and C3D10 element lines."""
    gmsh_exe = FREECAD_BIN / "gmsh.exe"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        brep_path = tmp_dir / "part.brep"
        geo_path = tmp_dir / "mesh.geo"
        inp_mesh_path = tmp_dir / "mesh.inp"

        shape.exportBrep(str(brep_path))
        geo_content = f"""SetFactory("OpenCASCADE");
Merge "{brep_path.as_posix()}";
Mesh.CharacteristicLengthMin = {lc_min};
Mesh.CharacteristicLengthMax = {lc_max};
Mesh.ElementOrder = 2;
Mesh.SecondOrderIncomplete = 1;
Mesh 3;
Save "{inp_mesh_path.as_posix()}";
"""
        geo_path.write_text(geo_content, encoding="utf-8")
        proc = subprocess.run([str(gmsh_exe), str(geo_path), "-"], capture_output=True, text=True, timeout=180, check=False)
        if proc.returncode != 0 or not inp_mesh_path.is_file():
            raise RuntimeError(f"Gmsh failed: {proc.stderr[-800:]}")

        nodes: dict[int, tuple[float, float, float]] = {}
        c3d10_lines: list[str] = []
        mode: str | None = None
        with inp_mesh_path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("**"):
                    continue
                if line.startswith("*"):
                    up = line.upper()
                    if up.startswith("*NODE"):
                        mode = "NODE"
                    elif up.startswith("*ELEMENT") and "C3D10" in up:
                        mode = "C3D10"
                    else:
                        mode = None
                    continue
                if mode == "NODE":
                    parts = [s.strip() for s in line.split(",")]
                    nodes[int(parts[0])] = (float(parts[1]), float(parts[2]), float(parts[3]))
                elif mode == "C3D10":
                    c3d10_lines.append(line)

        if not c3d10_lines:
            raise RuntimeError("No C3D10 elements generated.")
        return nodes, c3d10_lines


def _run_ccx_job(
    nodes: dict[int, tuple[float, float, float]],
    c3d10_lines: list[str],
    E_MPa: float,
    nu: float,
    boundary_lines: list[str],
    cload_lines: list[str],
) -> tuple[dict[int, tuple[float, float, float]], dict[int, float]]:
    """Run CalculiX ccx and return nodal displacements (dx, dy, dz) and nodal von Mises stresses."""
    ccx_exe = FREECAD_BIN / "ccx.exe"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        job_inp = tmp_dir / "job.inp"

        node_block = "\n".join(f"{nid}, {x}, {y}, {z}" for nid, (x, y, z) in nodes.items())
        elem_block = "\n".join(c3d10_lines)
        bc_block = "\n".join(boundary_lines)
        cload_block = "\n".join(cload_lines)

        inp_text = f"""*NODE
{node_block}
*ELEMENT, TYPE=C3D10, ELSET=EALL
{elem_block}
*MATERIAL, NAME=STEEL
*ELASTIC
{E_MPa}, {nu}
*SOLID SECTION, ELSET=EALL, MATERIAL=STEEL
*STEP
*STATIC
*BOUNDARY
{bc_block}
*CLOAD
{cload_block}
*NODE FILE
U
*EL FILE
S
*END STEP
"""
        job_inp.write_text(inp_text, encoding="utf-8")
        proc = subprocess.run([str(ccx_exe), "job"], cwd=str(tmp_dir), capture_output=True, text=True, timeout=180, check=False)
        frd_path = tmp_dir / "job.frd"
        if proc.returncode != 0 or not frd_path.is_file():
            raise RuntimeError(f"CalculiX failed: {proc.stdout[-600:]} {proc.stderr[-600:]}")

        disp: dict[int, tuple[float, float, float]] = {}
        vm_stress: dict[int, float] = {}
        section: str | None = None
        for raw in frd_path.open("r", encoding="utf-8", errors="replace"):
            if raw.startswith(" -4  DISP"):
                section = "DISP"
                continue
            if raw.startswith(" -4  STRESS"):
                section = "STRESS"
                continue
            if raw.startswith(" -3"):
                section = None
                continue
            if raw.startswith(" -1") and section in ("DISP", "STRESS"):
                nid = int(raw[3:13].strip())
                vals = []
                for idx in range(13, len(raw.rstrip("\r\n")), 12):
                    chunk = raw[idx : idx + 12].strip()
                    if chunk:
                        try:
                            vals.append(float(chunk))
                        except ValueError:
                            pass
                if section == "DISP" and len(vals) >= 3:
                    disp[nid] = (vals[0], vals[1], vals[2])
                elif section == "STRESS" and len(vals) >= 6:
                    sxx, syy, szz, sxy, syz, szx = vals[:6]
                    vm = math.sqrt(
                        0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2 + 6.0 * (sxy ** 2 + syz ** 2 + szx ** 2))
                    )
                    vm_stress[nid] = vm

        return disp, vm_stress


def run_elastic_fea_benchmarks() -> dict:
    """Run Level 1 Elastic FEA submodels for bolt stiffness (kb) and member stiffness (km)."""
    E_MPa = 207000.0
    nu = 0.29
    F_test_N = 4500.0

    # --- Submodel 1: Bolt Grip Stiffness & Stress (ld=24 mm @ d=10 mm, lt=12 mm @ dt_eq=8.5935 mm) ---
    ld_mm = 24.0
    lt_mm = 12.0
    l_grip = ld_mm + lt_mm  # 36.0 mm
    dt_eq = math.sqrt(4.0 * 58.0 / math.pi)
    cyl_unthreaded = Part.makeCylinder(10.0 / 2.0, ld_mm, App.Vector(0.0, 0.0, 0.0))
    cyl_threaded = Part.makeCylinder(dt_eq / 2.0, lt_mm, App.Vector(0.0, 0.0, ld_mm))
    bolt_grip_shape = cyl_unthreaded.fuse(cyl_threaded)

    b_nodes, b_elems = _mesh_and_parse_gmsh(bolt_grip_shape, lc_min=1.3, lc_max=2.4)
    bot_nodes = [nid for nid, (_, _, z) in b_nodes.items() if z <= 0.05]
    top_nodes = [nid for nid, (_, _, z) in b_nodes.items() if z >= l_grip - 0.05]

    # Pick one center-ish node at z=0 to restrain UX, UY without Poisson locking
    pin_node = min(bot_nodes, key=lambda n: b_nodes[n][0] ** 2 + b_nodes[n][1] ** 2)
    b_bc = [f"{n}, 3, 3, 0.0" for n in bot_nodes]
    b_bc.append(f"{pin_node}, 1, 2, 0.0")
    # Prevent rotation about Z using one off-center bottom node
    rot_node = max(bot_nodes, key=lambda n: b_nodes[n][0] ** 2 + b_nodes[n][1] ** 2)
    b_bc.append(f"{rot_node}, 2, 2, 0.0")

    fz_bolt = F_test_N / len(top_nodes)
    b_cload = [f"{n}, 3, {fz_bolt:.6f}" for n in top_nodes]
    b_disp, b_vm = _run_ccx_job(b_nodes, b_elems, E_MPa, nu, b_bc, b_cload)

    uz_top_mean = sum(b_disp[n][2] for n in top_nodes) / len(top_nodes)
    kb_fea_N_mm = F_test_N / uz_top_mean

    # Mid-threaded stress (z between 28 and 34 mm, away from fillet & top load)
    thr_mid_nodes = [nid for nid, (_, _, z) in b_nodes.items() if 28.0 <= z <= 34.0 and nid in b_vm]
    vm_thr_mean_MPa = sum(b_vm[n] for n in thr_mid_nodes) / len(thr_mid_nodes)

    # --- Submodel 2: Clamped Members Stiffness (60x60x36 mm steel block with 10.5 mm hole) ---
    block_w = 60.0
    d_hole = 10.5
    dw_mm = 15.0
    outer_box = Part.makeBox(block_w, block_w, l_grip, App.Vector(-block_w / 2.0, -block_w / 2.0, 0.0))
    hole_cyl = Part.makeCylinder(d_hole / 2.0, l_grip + 2.0, App.Vector(0.0, 0.0, -1.0))
    member_shape = outer_box.cut(hole_cyl)

    m_nodes, m_elems = _mesh_and_parse_gmsh(member_shape, lc_min=2.2, lc_max=4.8)
    r_max = dw_mm / 2.0 + 0.6
    m_bot_ann = [
        nid for nid, (x, y, z) in m_nodes.items()
        if z <= 0.05 and (d_hole / 2.0 - 0.3) <= math.hypot(x, y) <= r_max
    ]
    m_top_ann = [
        nid for nid, (x, y, z) in m_nodes.items()
        if z >= l_grip - 0.05 and (d_hole / 2.0 - 0.3) <= math.hypot(x, y) <= r_max
    ]

    m_bc = [f"{n}, 3, 3, 0.0" for n in m_bot_ann]
    # Restrain rigid-body translation/rotation at two outer bottom corners
    corner1 = min(m_nodes, key=lambda n: (m_nodes[n][0] + 30.0) ** 2 + (m_nodes[n][1] + 30.0) ** 2 + m_nodes[n][2] ** 2)
    corner2 = min(m_nodes, key=lambda n: (m_nodes[n][0] - 30.0) ** 2 + (m_nodes[n][1] + 30.0) ** 2 + m_nodes[n][2] ** 2)
    m_bc.append(f"{corner1}, 1, 2, 0.0")
    m_bc.append(f"{corner2}, 2, 2, 0.0")

    fz_mem = -F_test_N / len(m_top_ann)
    m_cload = [f"{n}, 3, {fz_mem:.6f}" for n in m_top_ann]
    m_disp, _ = _run_ccx_job(m_nodes, m_elems, E_MPa, nu, m_bc, m_cload)

    uz_mem_mean = abs(sum(m_disp[n][2] for n in m_top_ann) / len(m_top_ann))
    km_fea_N_mm = F_test_N / uz_mem_mean

    return {
        "solver": "CalculiX 2.x + Gmsh C3D10 (Level 1 Elastic)",
        "test_load_N": F_test_N,
        "bolt_submodel": {
            "node_count": len(b_nodes),
            "element_count": len(b_elems),
            "uz_top_mean_mm": round(uz_top_mean, 6),
            "kb_fea_N_mm": round(kb_fea_N_mm, 2),
            "kb_fea_MN_m": round(kb_fea_N_mm / 1e3, 3),
            "vm_threaded_service_MPa": round(vm_thr_mean_MPa, 2),
            "vm_threaded_overload_4x_MPa": round(vm_thr_mean_MPa * 4.0, 2),
        },
        "member_submodel": {
            "node_count": len(m_nodes),
            "element_count": len(m_elems),
            "annulus_loaded_nodes": len(m_top_ann),
            "uz_annulus_mean_mm": round(uz_mem_mean, 6),
            "km_fea_N_mm": round(km_fea_N_mm, 2),
            "km_fea_MN_m": round(km_fea_N_mm / 1e3, 3),
        },
    }


def main() -> None:
    cad_info = build_cad_assembly()
    fea_info = run_elastic_fea_benchmarks()

    # Merge into metrics.json if present
    metrics_path = OUT_DIR / "metrics.json"
    if metrics_path.is_file():
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        kb_ana = metrics["analytical_results"]["kb_N_mm"]
        km_ana = metrics["analytical_results"]["km_rotscher_N_mm"]
        fea_info["comparison_vs_analytical"] = {
            "kb_diff_pct": round((fea_info["bolt_submodel"]["kb_fea_N_mm"] - kb_ana) / kb_ana * 100.0, 2),
            "km_diff_pct": round((fea_info["member_submodel"]["km_fea_N_mm"] - km_ana) / km_ana * 100.0, 2),
            "C_fea": round(
                fea_info["bolt_submodel"]["kb_fea_N_mm"]
                / (fea_info["bolt_submodel"]["kb_fea_N_mm"] + fea_info["member_submodel"]["km_fea_N_mm"]),
                5,
            ),
        }
        metrics["cad_export"] = cad_info
        metrics["fea_elastic"] = fea_info
        metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    (OUT_DIR / "fea_metrics.json").write_text(json.dumps({"cad_export": cad_info, "fea_elastic": fea_info}, indent=2), encoding="utf-8")
    print(json.dumps({"cad_export": cad_info, "fea_elastic": fea_info}, indent=2))


if __name__ == "__main__":
    main()
