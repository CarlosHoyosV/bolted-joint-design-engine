"""Case 02: Parametric 3D CAD Assembly (FreeCAD 26.3) + Level 2 Elastic & Level 3 Contact FEA.

Models the 3-bolt eccentric wall-mounted bracket (Juvinall 10.4 & 10.5):
- Bolts at E(0, 100), D_L(-150, 400), D_R(+150, 400) mm
- Service load P = 24,000 N downward (-Y) at arm L = 500 mm, eccentricity ex = +150 mm

Run with FreeCAD 26.3 Python:
    "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" cases/02_wall_bracket_eccentric/build_cad_and_fea.py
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
import MeshPart  # type: ignore
import Part  # type: ignore

# Re-import stdlib modules after FreeCAD init
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FREECAD_BIN = Path(os.environ.get("FREECAD_BIN_DIR", r"C:\Program Files\FreeCAD 26.3\bin"))
CASE_DIR = Path(__file__).resolve().parent
OUT_DIR = CASE_DIR / "outputs"

BOLT_XY = {
    "E": (0.0, 100.0),
    "D_L": (-150.0, 400.0),
    "D_R": (150.0, 400.0),
}

CCX_TET_FACES = (
    ("S1", (0, 1, 2)),
    ("S2", (0, 3, 1)),
    ("S3", (1, 3, 2)),
    ("S4", (2, 3, 0)),
)


def make_hex_prism_z(across_flats: float, height: float, cx: float, cy: float, z0: float) -> Part.Shape:
    r_c = across_flats / math.sqrt(3.0)
    pts = [
        App.Vector(cx + r_c * math.cos(math.radians(60 * i)), cy + r_c * math.sin(math.radians(60 * i)), z0)
        for i in range(6)
    ]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0.0, 0.0, height))


def make_bracket_solid(with_holes: bool = True) -> Part.Shape:
    """Create top-shelf L-bracket: backplate (440x484x24) + top shelf (440x24x476) + 2 outer gussets."""
    back = Part.makeBox(440.0, 484.0, 24.0, App.Vector(-220.0, 0.0, 0.0))
    shelf = Part.makeBox(440.0, 24.0, 476.0, App.Vector(-220.0, 460.0, 24.0))

    # Outer gussets (x = -220..-200 and +200..+220) clear of bolt heads at x = +/-150
    gussets = []
    for gx in (-220.0, 200.0):
        pts = [
            App.Vector(gx, 0.0, 24.0),
            App.Vector(gx, 460.0, 24.0),
            App.Vector(gx, 460.0, 500.0),
            App.Vector(gx, 0.0, 24.0),
        ]
        g_face = Part.Face(Part.makePolygon(pts))
        gussets.append(g_face.extrude(App.Vector(20.0, 0.0, 0.0)))

    bracket = back.fuse(shelf).fuse(gussets[0]).fuse(gussets[1])
    if with_holes:
        for bx, by in BOLT_XY.values():
            hole = Part.makeCylinder(11.0, 28.0, App.Vector(bx, by, -2.0))
            bracket = bracket.cut(hole)
    return bracket


def build_cad_assembly() -> dict:
    """Build full 3D FreeCAD assembly and export .FCStd, .STEP, .DXF, .STL."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = App.newDocument("WallBracketAssembly")

    wall = Part.makeBox(480.0, 520.0, 25.0, App.Vector(-240.0, -15.0, -25.0))
    for bx, by in BOLT_XY.values():
        wall = wall.cut(Part.makeCylinder(11.0, 28.0, App.Vector(bx, by, -26.5)))

    wall_obj = doc.addObject("Part::Feature", "Fixed_Wall_Plate")
    wall_obj.Shape = wall

    bracket_obj = doc.addObject("Part::Feature", "Cantilever_Bracket")
    bracket_obj.Shape = make_bracket_solid(with_holes=True)

    # 3x M20x2.5x65 Hex Bolts + Washers + Nuts
    for label, (bx, by) in BOLT_XY.items():
        w_front = doc.addObject("Part::Feature", f"Washer_Front_{label}")
        w_front.Shape = Part.makeCylinder(18.5, 3.0, App.Vector(bx, by, 24.0)).cut(
            Part.makeCylinder(11.0, 4.0, App.Vector(bx, by, 23.5))
        )
        head = make_hex_prism_z(30.0, 12.5, bx, by, 27.0)
        shank = Part.makeCylinder(10.0, 65.0, App.Vector(bx, by, -38.0))
        bolt_obj = doc.addObject("Part::Feature", f"Bolt_M20_{label}")
        bolt_obj.Shape = head.fuse(shank)

        nut = make_hex_prism_z(30.0, 18.0, bx, by, -43.0).cut(
            Part.makeCylinder(9.2, 20.0, App.Vector(bx, by, -44.0))
        )
        nut_obj = doc.addObject("Part::Feature", f"Nut_M20_{label}")
        nut_obj.Shape = nut

    doc.recompute()

    fcstd_path = OUT_DIR / "wall_bracket_assembly.FCStd"
    step_path = OUT_DIR / "wall_bracket_assembly.step"
    stl_path = OUT_DIR / "wall_bracket_assembly.stl"
    dxf_path = OUT_DIR / "wall_bracket_assembly.dxf"

    doc.saveAs(str(fcstd_path))
    export_objs = [o for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
    solids = [s for o in export_objs for s in o.Shape.Solids]
    compound = Part.makeCompound(solids)

    Part.export(export_objs, str(step_path))
    mesh = MeshPart.meshFromShape(Shape=compound, LinearDeflection=0.35, AngularDeflection=0.4, Relative=False)
    mesh.write(str(stl_path))

    dxf_ok = False
    try:
        import importDXF  # type: ignore

        importDXF.export(export_objs, str(dxf_path))
        dxf_ok = dxf_path.is_file() and dxf_path.stat().st_size > 0
    except Exception:
        dxf_ok = False

    vol_cm3 = float(compound.Volume) / 1000.0
    mass_kg = (float(compound.Volume) * 1e-9) * 7850.0
    App.closeDocument(doc.Name)

    return {
        "fcstd": fcstd_path.name,
        "step": step_path.name,
        "stl": stl_path.name,
        "dxf": dxf_path.name if dxf_ok else None,
        "solid_count": len(solids),
        "stl_facets": int(mesh.CountFacets),
        "total_volume_cm3": round(vol_cm3, 2),
        "total_mass_kg": round(mass_kg, 2),
    }


def _mesh_brep_gmsh(brep_path: Path, lc_min: float, lc_max: float) -> tuple[dict[int, tuple[float, float, float]], dict[int, list[int]]]:
    gmsh_exe = FREECAD_BIN / "gmsh.exe"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        geo_path = tmp_dir / "mesh.geo"
        inp_path = tmp_dir / "mesh.inp"
        geo_path.write_text(
            f"""SetFactory("OpenCASCADE");
Merge "{brep_path.as_posix()}";
Mesh.CharacteristicLengthMin = {lc_min};
Mesh.CharacteristicLengthMax = {lc_max};
Mesh.ElementOrder = 2;
Mesh.SecondOrderIncomplete = 1;
Mesh 3;
Save "{inp_path.as_posix()}";
""",
            encoding="utf-8",
        )
        proc = subprocess.run([str(gmsh_exe), str(geo_path), "-"], capture_output=True, text=True, timeout=180, check=False)
        if proc.returncode != 0 or not inp_path.is_file():
            raise RuntimeError(f"Gmsh failed: {proc.stderr[-800:]}")

        nodes: dict[int, tuple[float, float, float]] = {}
        elems: dict[int, list[int]] = {}
        mode: str | None = None
        with inp_path.open("r", encoding="utf-8", errors="replace") as fh:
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
                    p = [s.strip() for s in line.split(",")]
                    nodes[int(p[0])] = (float(p[1]), float(p[2]), float(p[3]))
                elif mode == "C3D10":
                    p = [int(s.strip()) for s in line.split(",") if s.strip()]
                    elems[p[0]] = p[1:]
        if not elems:
            raise RuntimeError("No C3D10 elements generated.")
        return nodes, elems


def _offset_mesh(nodes: dict, elems: dict, noff: int, eoff: int) -> tuple[dict, dict]:
    return (
        {nid + noff: c for nid, c in nodes.items()},
        {eid + eoff: [n + noff for n in nids] for eid, nids in elems.items()},
    )


def _find_plane_faces(
    nodes: dict[int, tuple[float, float, float]],
    elems: dict[int, list[int]],
    z_target: float,
    z_tol: float = 0.08,
    xy_center: tuple[float, float] | None = None,
    r_min: float = 0.0,
    r_max: float = 1e6,
    centroid_side: str | None = None,
) -> list[tuple[int, str]]:
    faces: list[tuple[int, str]] = []
    cx0, cy0 = xy_center if xy_center else (0.0, 0.0)
    for eid, nids in elems.items():
        if centroid_side is not None:
            zc = sum(nodes[nids[i]][2] for i in range(4)) / 4.0
            if centroid_side == "above" and zc <= z_target:
                continue
            if centroid_side == "below" and zc >= z_target:
                continue
        for fname, (i0, i1, i2) in CCX_TET_FACES:
            pts = (nodes[nids[i0]], nodes[nids[i1]], nodes[nids[i2]])
            if all(abs(p[2] - z_target) <= z_tol for p in pts):
                if xy_center is None or all((r_min - 0.15) <= math.hypot(p[0] - cx0, p[1] - cy0) <= (r_max + 0.15) for p in pts):
                    faces.append((eid, fname))
    return faces


def _parse_frd_last_step(frd_path: Path) -> tuple[dict[int, tuple[float, float, float]], dict[int, tuple[float, ...]]]:
    disp: dict[int, tuple[float, float, float]] = {}
    stress: dict[int, tuple[float, ...]] = {}
    section: str | None = None
    for raw in frd_path.open("r", encoding="utf-8", errors="replace"):
        if raw.startswith(" -4  DISP"):
            section = "DISP"
            disp = {}
            continue
        if raw.startswith(" -4  STRESS"):
            section = "STRESS"
            stress = {}
            continue
        if raw.startswith(" -3"):
            section = None
            continue
        if raw.startswith(" -1") and section in ("DISP", "STRESS"):
            nid = int(raw[3:13].strip())
            vals = []
            for idx in range(13, len(raw.rstrip("\r\n")), 12):
                c = raw[idx : idx + 12].strip()
                if c:
                    try:
                        vals.append(float(c))
                    except ValueError:
                        pass
            if section == "DISP" and len(vals) >= 3:
                disp[nid] = (vals[0], vals[1], vals[2])
            elif section == "STRESS" and len(vals) >= 6:
                stress[nid] = tuple(vals[:6])
    return disp, stress


def _vm_from_tensor(t: tuple[float, ...]) -> float:
    sxx, syy, szz, sxy, syz, szx = t[:6]
    return math.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2 + 6.0 * (sxy ** 2 + syz ** 2 + szx ** 2)))


def run_level2_elastic_fea() -> dict:
    """Level 2: Linear Elastic FEA on fused bracket + 3 M20 bolt shanks (P = 24 kN)."""
    ccx_exe = FREECAD_BIN / "ccx.exe"
    bracket = make_bracket_solid(with_holes=False)
    for bx, by in BOLT_XY.values():
        shank = Part.makeCylinder(10.0, 22.0, App.Vector(bx, by, -20.0))
        bracket = bracket.fuse(shank)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        brep_path = tmp_dir / "l2.brep"
        bracket.exportBrep(str(brep_path))
        nodes, elems = _mesh_brep_gmsh(brep_path, lc_min=10.0, lc_max=22.0)

        fix_bolts = [nid for nid, (_, _, z) in nodes.items() if z <= -19.8]
        pivot_a = [nid for nid, (_, y, z) in nodes.items() if y <= 1.5 and abs(z) <= 1.5]
        load_nodes = [
            nid for nid, (x, y, z) in nodes.items()
            if 482.5 <= y <= 485.5 and 120.0 <= x <= 180.0 and 465.0 <= z <= 500.5
        ]
        if not load_nodes:
            raise RuntimeError("No load nodes found on bracket shelf.")

        fy_node = -24000.0 / len(load_nodes)
        node_blk = "\n".join(f"{nid}, {x:.5f}, {y:.5f}, {z:.5f}" for nid, (x, y, z) in sorted(nodes.items()))
        elem_blk = "\n".join(f"{eid}, " + ", ".join(str(n) for n in nids) for eid, nids in sorted(elems.items()))
        bc_blk = "\n".join(f"{n}, 1, 3, 0.0" for n in fix_bolts) + "\n" + "\n".join(f"{n}, 3, 3, 0.0" for n in pivot_a)
        cload_blk = "\n".join(f"{n}, 2, {fy_node:.6f}" for n in load_nodes)

        inp = f"""*NODE
{node_blk}
*ELEMENT, TYPE=C3D10, ELSET=EALL
{elem_blk}
*MATERIAL, NAME=STEEL
*ELASTIC
207000.0, 0.29
*SOLID SECTION, ELSET=EALL, MATERIAL=STEEL
*STEP
*STATIC
*BOUNDARY
{bc_blk}
*CLOAD
{cload_blk}
*NODE FILE
U
*EL FILE
S
*END STEP
"""
        (tmp_dir / "job.inp").write_text(inp, encoding="utf-8")
        env = os.environ.copy()
        env["OMP_NUM_THREADS"] = str(min(os.cpu_count() or 4, 8))
        proc = subprocess.run([str(ccx_exe), "job"], cwd=str(tmp_dir), env=env, capture_output=True, text=True, timeout=180, check=False)
        frd_path = tmp_dir / "job.frd"
        if proc.returncode != 0 or not frd_path.is_file():
            raise RuntimeError(f"Level 2 CCX failed: {proc.stdout[-800:]}")
        disp, stress = _parse_frd_last_step(frd_path)

    bolt_vm_mean: dict[str, float] = {}
    bolt_vm_max: dict[str, float] = {}
    for label, (bx, by) in BOLT_XY.items():
        bnodes = [
            nid for nid, (x, y, z) in nodes.items()
            if -14.0 <= z <= -2.0 and math.hypot(x - bx, y - by) <= 10.5 and nid in stress
        ]
        vms = [_vm_from_tensor(stress[n]) for n in bnodes]
        bolt_vm_mean[label] = round(sum(vms) / len(vms), 2)
        bolt_vm_max[label] = round(max(vms), 2)

    tip_disp = max(abs(disp[n][1]) for n in load_nodes if n in disp)
    return {
        "solver": "CalculiX 2.x + Gmsh C3D10 (Level 2 Linear Elastic)",
        "service_load_N": 24000.0,
        "node_count": len(nodes),
        "element_count": len(elems),
        "bracket_tip_deflection_mm": round(tip_disp, 3),
        "bolt_vm_mean_MPa": bolt_vm_mean,
        "bolt_vm_max_MPa": bolt_vm_max,
    }


def _parse_cfz_by_step(dat_text: str) -> dict[int, float]:
    cfz: dict[int, float] = {}
    lines = dat_text.splitlines()
    i = 0
    while i < len(lines):
        if "total surface force (fx,fy,fz)" in lines[i]:
            m_t = re.search(r"and time\s+([0-9.E+\-]+)", lines[i], re.IGNORECASE)
            s_idx = int(math.ceil(float(m_t.group(1)) - 1e-6)) if m_t else (len(cfz) + 1)
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                nums = [float(x) for x in lines[j].split()]
                if len(nums) >= 3:
                    cfz[s_idx] = abs(nums[2])
        i += 1
    return cfz


def run_level3_contact_fea(mu_val: float, label_tag: str) -> dict:
    """Level 3: Nonlinear Contact (z=0) + Calibrated Thermal Preload across the 3 M20 bolts."""
    ccx_exe = FREECAD_BIN / "ccx.exe"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. WALL (z = -20..0)
        wall = Part.makeBox(460.0, 510.0, 20.0, App.Vector(-230.0, -10.0, -20.0))
        wall_brep = tmp_dir / "wall.brep"
        wall.exportBrep(str(wall_brep))
        n_wall, e_wall = _mesh_brep_gmsh(wall_brep, lc_min=13.0, lc_max=28.0)

        # 2. BRACKET (z = 0..24 backplate with 3x D=22 mm holes + shelf + gussets)
        br_shape = make_bracket_solid(with_holes=True)
        br_brep = tmp_dir / "bracket.brep"
        br_shape.exportBrep(str(br_brep))
        n_br, e_br = _mesh_brep_gmsh(br_brep, lc_min=11.0, lc_max=25.0)

        # 3. Three continuous M20 bolts (z = -20..36.5)
        bolt_meshes: dict[str, tuple[dict, dict]] = {}
        for lbl, (bx, by) in BOLT_XY.items():
            shank = Part.makeCylinder(10.0, 44.0, App.Vector(bx, by, -20.0))
            head = Part.makeCylinder(15.0, 12.5, App.Vector(bx, by, 24.0))
            b_brep = tmp_dir / f"bolt_{lbl}.brep"
            shank.fuse(head).exportBrep(str(b_brep))
            bolt_meshes[lbl] = _mesh_brep_gmsh(b_brep, lc_min=4.5, lc_max=7.5)

    # Combine with offsets
    noff = max(n_wall) + 1000
    eoff = max(e_wall) + 1000
    n_br, e_br = _offset_mesh(n_br, e_br, noff, eoff)

    noff = max(n_br) + 1000
    eoff = max(e_br) + 1000
    b_meta: dict[str, tuple[dict, dict]] = {}
    for lbl, (nb, eb) in bolt_meshes.items():
        nbo, ebo = _offset_mesh(nb, eb, noff, eoff)
        b_meta[lbl] = (nbo, ebo)
        noff = max(nbo) + 1000
        eoff = max(ebo) + 1000

    all_nodes = {**n_wall, **n_br}
    all_elems = {**e_wall, **e_br}
    for nb, eb in b_meta.values():
        all_nodes.update(nb)
        all_elems.update(eb)

    # Surfaces
    master_wall = _find_plane_faces(n_wall, e_wall, z_target=0.0, centroid_side="below")
    slave_br = _find_plane_faces(n_br, e_br, z_target=0.0, centroid_side="above")

    tie_blocks: list[str] = []
    surf_blocks: list[str] = [
        "*SURFACE, NAME=MASTER_WALL, TYPE=ELEMENT\n" + "\n".join(f"{e}, {f}" for e, f in master_wall),
        "*SURFACE, NAME=SLAVE_WALL, TYPE=ELEMENT\n" + "\n".join(f"{e}, {f}" for e, f in slave_br),
    ]
    bolt_fix_wall: list[int] = []
    bolt_shank_nodes: list[int] = []
    bolt_eids: list[int] = []

    for lbl, (bx, by) in BOLT_XY.items():
        nb, eb = b_meta[lbl]
        bolt_eids.extend(eb.keys())
        bolt_fix_wall.extend(nid for nid, (_, _, z) in nb.items() if z <= -19.8)
        bolt_shank_nodes.extend(nid for nid, (_, _, z) in nb.items() if -12.0 <= z <= 22.0)

        bh = _find_plane_faces(nb, eb, z_target=24.0, xy_center=(bx, by), r_min=9.5, r_max=15.5, centroid_side="above")
        ba = _find_plane_faces(n_br, e_br, z_target=24.0, xy_center=(bx, by), r_min=10.5, r_max=28.0, centroid_side="below")
        if not bh or not ba:
            raise RuntimeError(f"Empty tie surface on bolt {lbl}: bh={len(bh)}, ba={len(ba)}")
        surf_blocks.append(f"*SURFACE, NAME=BH_{lbl}, TYPE=ELEMENT\n" + "\n".join(f"{e}, {f}" for e, f in bh))
        surf_blocks.append(f"*SURFACE, NAME=BA_{lbl}, TYPE=ELEMENT\n" + "\n".join(f"{e}, {f}" for e, f in ba))
        tie_blocks.append(f"*TIE, NAME=TIE_{lbl}, ADJUST=NO\nBH_{lbl}, BA_{lbl}")

    wall_fix = [nid for nid, (_, _, z) in n_wall.items() if z <= -19.8]
    load_nodes = [
        nid for nid, (x, y, z) in n_br.items()
        if 482.5 <= y <= 485.5 and 120.0 <= x <= 180.0 and 465.0 <= z <= 500.5
    ]

    plate_eids = sorted(list(e_wall.keys()) + list(e_br.keys()))
    bolt_eids = sorted(bolt_eids)

    def fmt_list(header: str, ids: list[int]) -> str:
        rows = [", ".join(str(x) for x in ids[i : i + 10]) for i in range(0, len(ids), 10)]
        return header + "\n" + "\n".join(rows)

    node_blk = "\n".join(f"{nid}, {x:.5f}, {y:.5f}, {z:.5f}" for nid, (x, y, z) in sorted(all_nodes.items()))
    elem_blk = "\n".join(f"{eid}, " + ", ".join(str(n) for n in nids) for eid, nids in sorted(all_elems.items()))
    fix_blk = "\n".join(f"{n}, 1, 3, 0.0" for n in (wall_fix + bolt_fix_wall))

    base_deck = f"""*NODE, NSET=NALL
{node_blk}
*ELEMENT, TYPE=C3D10, ELSET=EALL
{elem_blk}
{fmt_list("*ELSET, ELSET=E_PLATES", plate_eids)}
{fmt_list("*ELSET, ELSET=E_BOLTS", bolt_eids)}
{fmt_list("*NSET, NSET=BOLT_SHANK", bolt_shank_nodes)}
*MATERIAL, NAME=PLATE_STEEL
*ELASTIC
207000.0, 0.29
*EXPANSION
0.0
*MATERIAL, NAME=BOLT_STEEL
*ELASTIC
207000.0, 0.29
*EXPANSION
1.2E-5
*SOLID SECTION, ELSET=E_PLATES, MATERIAL=PLATE_STEEL
*SOLID SECTION, ELSET=E_BOLTS, MATERIAL=BOLT_STEEL
*INITIAL CONDITIONS, TYPE=TEMPERATURE
NALL, 0.0
{chr(10).join(surf_blocks)}
{chr(10).join(tie_blocks)}
*SURFACE INTERACTION, NAME=INT_WALL
*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR
1.0e5, 3.0, 0.01
*FRICTION
{mu_val:.2f}, 1.0e4
*CONTACT PAIR, INTERACTION=INT_WALL, TYPE=SURFACE TO SURFACE
SLAVE_WALL, MASTER_WALL
*BOUNDARY
{fix_blk}
"""

    ccx_env = os.environ.copy()
    ccx_env["OMP_NUM_THREADS"] = str(min(os.cpu_count() or 4, 8))

    # Target retained preload per M20 Class 8.8 bolt: 0.55 * 600 * 245 = 80,850 N -> 3 bolts = 242,550 N
    Fi_total_target = 3.0 * 80850.0
    dT_trial = -200.0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        cal_inp = base_deck + f"""*STEP, NLGEOM
*STATIC
1.0, 1.0, 1e-5, 1.0
*TEMPERATURE
BOLT_SHANK, {dT_trial:.4f}
*CONTACT PRINT, SLAVE=SLAVE_WALL, MASTER=MASTER_WALL
CF
*END STEP
"""
        (tmp_dir / "cal.inp").write_text(cal_inp, encoding="utf-8")
        p_cal = subprocess.run([str(ccx_exe), "cal"], cwd=str(tmp_dir), env=ccx_env, capture_output=True, text=True, timeout=180, check=False)
        if p_cal.returncode != 0 or not (tmp_dir / "cal.dat").is_file():
            raise RuntimeError(f"Case 02 calibration failed ({label_tag}): {p_cal.stdout[-800:]}")
        cfz_cal = _parse_cfz_by_step((tmp_dir / "cal.dat").read_text(encoding="utf-8", errors="replace")).get(1, 0.0)
        dT_exact = dT_trial * (Fi_total_target / max(cfz_cal, 1.0))

        fy_node = -24000.0 / len(load_nodes)
        cload_blk = "\n".join(f"{n}, 2, {fy_node:.6f}" for n in load_nodes)
        run_inp = base_deck + f"""*STEP, NLGEOM
*STATIC
1.0, 1.0, 1e-5, 1.0
*TEMPERATURE
BOLT_SHANK, {dT_exact:.4f}
*CONTACT PRINT, SLAVE=SLAVE_WALL, MASTER=MASTER_WALL
CF
*END STEP
*STEP, NLGEOM
*STATIC
1.0, 1.0, 1e-5, 1.0
*TEMPERATURE
BOLT_SHANK, {dT_exact:.4f}
*CLOAD
{cload_blk}
*CONTACT PRINT, SLAVE=SLAVE_WALL, MASTER=MASTER_WALL
CF
*NODE FILE
U
*EL FILE
S
*END STEP
"""
        (tmp_dir / "job.inp").write_text(run_inp, encoding="utf-8")
        p_run = subprocess.run([str(ccx_exe), "job"], cwd=str(tmp_dir), env=ccx_env, capture_output=True, text=True, timeout=300, check=False)
        if p_run.returncode != 0 or not (tmp_dir / "job.dat").is_file() or not (tmp_dir / "job.frd").is_file():
            raise RuntimeError(f"Case 02 nonlinear failed ({label_tag}): {p_run.stdout[-1000:]}")

        cfz_steps = _parse_cfz_by_step((tmp_dir / "job.dat").read_text(encoding="utf-8", errors="replace"))
        disp, stress = _parse_frd_last_step(tmp_dir / "job.frd")

    bolt_vm_mean: dict[str, float] = {}
    bolt_vm_max: dict[str, float] = {}
    bolt_szz_mean: dict[str, float] = {}
    for lbl, (nb, _) in b_meta.items():
        bnodes = [nid for nid, (_, _, z) in nb.items() if -10.0 <= z <= 2.0 and nid in stress]
        vms = [_vm_from_tensor(stress[n]) for n in bnodes]
        szzs = [stress[n][2] for n in bnodes]
        bolt_vm_mean[lbl] = round(sum(vms) / len(vms), 2)
        bolt_vm_max[lbl] = round(max(vms), 2)
        bolt_szz_mean[lbl] = round(sum(szzs) / len(szzs), 2)

    tip_disp = max(abs(disp[n][1]) for n in load_nodes if n in disp)
    return {
        "regime": label_tag,
        "friction_mu": mu_val,
        "total_nodes": len(all_nodes),
        "total_elements_c3d10": len(all_elems),
        "calibrated_dT_C": round(dT_exact, 2),
        "wall_normal_clamping_preload_N": round(cfz_steps.get(1, 0.0), 1),
        "wall_normal_clamping_loaded_N": round(cfz_steps.get(2, 0.0), 1),
        "bracket_tip_deflection_mm": round(tip_disp, 3),
        "bolt_vm_mean_MPa": bolt_vm_mean,
        "bolt_vm_max_MPa": bolt_vm_max,
        "bolt_axial_szz_mean_MPa": bolt_szz_mean,
    }


def main() -> None:
    cad_info = build_cad_assembly()
    l2_info = run_level2_elastic_fea()
    l3_fric = run_level3_contact_fea(mu_val=0.40, label_tag="Mode_A_Friction_0.40")
    l3_slip = run_level3_contact_fea(mu_val=0.01, label_tag="Mode_B_LowFriction_0.01")

    fea_payload = {
        "cad_export": cad_info,
        "fea_level2_elastic": l2_info,
        "fea_level3_contact_mu_040": l3_fric,
        "fea_level3_contact_mu_001": l3_slip,
    }

    metrics_path = OUT_DIR / "metrics.json"
    if metrics_path.is_file():
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        metrics.update(fea_payload)
        metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    (OUT_DIR / "fea_metrics.json").write_text(json.dumps(fea_payload, indent=2), encoding="utf-8")
    print(json.dumps(fea_payload, indent=2))


if __name__ == "__main__":
    main()
