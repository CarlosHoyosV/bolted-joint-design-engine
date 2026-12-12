"""Original English-first SVG technical diagrams for eccentric wall-mounted brackets (Case 02)."""

from __future__ import annotations

from pathlib import Path

from ..solvers import EccentricBracketResult
from .palette import COLORS, DRAFTING, STROKES


def generate_bracket_fbd_svg(res: EccentricBracketResult, out_path: Path) -> str:
    """Side-elevation sectioned FBD of the top-shelf wall-mounted bracket (Mode A)."""
    c = COLORS
    st = STROKES
    drf = DRAFTING
    out_path.parent.mkdir(parents=True, exist_ok=True)

    b_d = next(b for b in res.bolts if b.label == "D_R")
    b_e = next(b for b in res.bolts if b.label == "E")

    wx = 190.0
    ay = 420.0
    sc = 0.62

    y_e = ay - b_e.y_mm * sc
    y_d = ay - b_d.y_mm * sc
    y_top = ay - 460.0 * sc
    arm_x = wx + res.arm_z_mm * sc

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 520" width="920" height="520">
  <defs>
    <pattern id="wallHatch" width="10" height="10" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="10" stroke="{c["neutral_muted"]}" stroke-width="1.2"/>
    </pattern>
    <marker id="arrBlk" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["primary_slate"]}"/>
    </marker>
    <marker id="arrRed" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["accent_load"]}"/>
    </marker>
    <marker id="arrBlu" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["steel_blue_dark"]}"/>
    </marker>
  </defs>

  <rect width="920" height="520" fill="{c["surface_canvas"]}"/>
  <text x="32" y="34" fill="{c["primary_slate"]}" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700">Free-Body Diagram (Elevation) — Eccentric Wall Bracket (Mode A: Pivot &amp; Tension)</text>
  <text x="32" y="54" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="12">P_serv = {res.service_load_N/1e3:.1f} kN | nd = {res.design_factor_nd:.1f} | Design Overload P_ov = {res.overload_N/1e3:.1f} kN | Arm L = {res.arm_z_mm:.0f} mm</text>

  <!-- Fixed Wall -->
  <rect x="130" y="95" width="60" height="360" fill="{c["surface_panel"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>
  <rect x="130" y="95" width="60" height="360" fill="url(#wallHatch)" stroke="none"/>

  <!-- Top-Shelf Bracket & Outer Diagonal Gusset -->
  <rect x="{wx}" y="{y_top:.1f}" width="18" height="{ay - y_top:.1f}" fill="{c["fill_plate_b"]}" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}"/>
  <rect x="{wx + 18}" y="{y_top:.1f}" width="{arm_x - wx - 18:.1f}" height="18" fill="{c["fill_plate_b"]}" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}"/>
  <polygon points="{wx+18},{ay:.1f} {wx+18},{y_top + 18:.1f} {arm_x:.1f},{y_top + 18:.1f}" fill="{c["fill_plate_a"]}" fill-opacity="0.65" stroke="{c["neutral_muted"]}" stroke-width="{st["medium"]}"/>

  <!-- Bolts D & E -->
  <rect x="{wx - 24}" y="{y_d - 7:.1f}" width="52" height="14" fill="{c["fill_bolt_head"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>
  <line x1="{wx - 36}" y1="{y_d:.1f}" x2="{wx + 38}" y2="{y_d:.1f}" stroke="{c["primary_slate"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="6,3"/>
  <rect x="{wx - 24}" y="{y_e - 7:.1f}" width="52" height="14" fill="{c["fill_bolt_head"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>
  <line x1="{wx - 36}" y1="{y_e:.1f}" x2="{wx + 38}" y2="{y_e:.1f}" stroke="{c["primary_slate"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="6,3"/>

  <!-- Tension Vectors -->
  <line x1="{wx + 34}" y1="{y_d:.1f}" x2="{wx - 68}" y2="{y_d:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["vector"]}" marker-end="url(#arrBlu)"/>
  <text x="{wx - 74}" y="{y_d - 8:.1f}" text-anchor="end" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">2 × FD = {2*b_d.tension_overload_N/1e3:.2f} kN</text>
  <text x="{wx - 74}" y="{y_d + 12:.1f}" text-anchor="end" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11">(FD = {b_d.tension_overload_N/1e3:.2f} kN each)</text>

  <line x1="{wx + 34}" y1="{y_e:.1f}" x2="{wx - 34}" y2="{y_e:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="2.0" marker-end="url(#arrBlu)"/>
  <text x="{wx - 40}" y="{y_e + 4:.1f}" text-anchor="end" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">FE = {b_e.tension_overload_N/1e3:.2f} kN</text>

  <!-- Pivot Point A -->
  <circle cx="{wx}" cy="{ay:.1f}" r="5" fill="{c["accent_load"]}"/>
  <text x="{wx - 10}" y="{ay + 20:.1f}" text-anchor="end" fill="{c["accent_load"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700">Pivot A (y=0)</text>

  <!-- External Load Vector P_ov at top tip (centered above arrow, clear of spec table) -->
  <line x1="{arm_x:.1f}" y1="{y_top - 52:.1f}" x2="{arm_x:.1f}" y2="{y_top - 2:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["vector"]}" marker-end="url(#arrRed)"/>
  <text x="{arm_x:.1f}" y="{y_top - 64:.1f}" text-anchor="middle" fill="{c["accent_load"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">P_ov = {res.overload_N/1e3:.0f} kN (P_serv = {res.service_load_N/1e3:.0f} kN)</text>

  <!-- Dimensions -->
  <g stroke="{c["neutral_muted"]}" stroke-width="{st["auxiliary"]}">
    <line x1="{wx}" y1="455" x2="{arm_x:.1f}" y2="455" marker-start="url(#arrBlk)" marker-end="url(#arrBlk)"/>
    <line x1="{arm_x:.1f}" y1="{y_top + 18:.1f}" x2="{arm_x:.1f}" y2="462" stroke-dasharray="3,3"/>
    <line x1="{wx + 46}" y1="{ay:.1f}" x2="{wx + 46}" y2="{y_e:.1f}" marker-start="url(#arrBlk)" marker-end="url(#arrBlk)"/>
    <line x1="{wx + 88}" y1="{ay:.1f}" x2="{wx + 88}" y2="{y_d:.1f}" marker-start="url(#arrBlk)" marker-end="url(#arrBlk)"/>
  </g>
  <text x="{(wx + arm_x)/2:.1f}" y="474" text-anchor="middle" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">L = {res.arm_z_mm:.0f} mm</text>
  <text x="{wx + 52}" y="{(ay + y_e)/2 + 4:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">100 mm</text>
  <text x="{wx + 94}" y="{(ay + y_d)/2 + 4:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">400 mm</text>

  <!-- ISO Specification Table (sharp 90-deg corners) -->
  <rect x="600" y="95" width="295" height="232" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="600" y="95" width="295" height="28" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="612" y="114" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700" letter-spacing="0.4">MODE A: FRICTION-CARRIED SHEAR</text>
  <text x="612" y="144" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">ISO Class : {res.mode_a_recommended_grade} (Sp = 650 MPa)</text>
  <line x1="600" y1="152" x2="895" y2="152" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="612" y="168" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11">FD (ov)   : {res.mode_a_max_tension_N/1e3:.2f} kN</text>
  <line x1="600" y1="176" x2="895" y2="176" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="612" y="192" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11">At req    : {res.mode_a_At_req_mm2:.2f} mm²</text>
  <line x1="600" y1="200" x2="895" y2="200" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="612" y="216" fill="{c["secondary_ok"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">Optimal   : {res.mode_a_recommended_size} (At = 157 mm²)</text>
  <line x1="600" y1="226" x2="895" y2="226" stroke="{drf["panel_border"]}" stroke-width="0.9"/>
  <text x="612" y="248" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">Retained Fi: 0.55 Sp At (μ=0.40)</text>
  <text x="612" y="270" fill="{c["secondary_ok"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">F_fric cap.: {res.mode_a_friction_available_N/1e3:.2f} kN &gt; 24 kN</text>
  <text x="612" y="298" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="10">See Mode B for zero-friction shear</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path.name


def generate_eccentric_shear_vectors_svg(res: EccentricBracketResult, out_path: Path) -> str:
    """Front-plane eccentric shear vector diagram (Mode B)."""
    c = COLORS
    st = STROKES
    drf = DRAFTING
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ox, oy = 260.0, 250.0
    sc = 0.72

    def pt_px(x_mm: float, y_mm: float) -> tuple[float, float]:
        return ox + (x_mm - res.centroid_x_mm) * sc, oy - (y_mm - res.centroid_y_mm) * sc

    f_scale = 0.95 / 1000.0

    bolt_svg: list[str] = []
    for b in res.bolts:
        bx, by = pt_px(b.x_mm, b.y_mm)
        bolt_svg.append(
            f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{c["neutral_muted"]}" stroke-width="1.2" stroke-dasharray="4,3"/>'
        )
        is_crit = b.label == res.critical_bolt_label
        b_col = c["accent_load"] if is_crit else c["steel_blue_dark"]
        bolt_svg.append(
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="11" fill="{c["fill_bolt"]}" stroke="{b_col}" stroke-width="2.0"/>'
        )
        bolt_svg.append(
            f'<text x="{bx - 20:.1f}" y="{by - 14:.1f}" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700">{b.label}</text>'
        )

        f1_dy = -b.primary_shear_y_N * f_scale
        bolt_svg.append(
            f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx:.1f}" y2="{by + f1_dy:.1f}" stroke="{c["secondary_ok"]}" stroke-width="2.2" marker-end="url(#arrGrn)"/>'
        )
        f2_dx = b.secondary_shear_x_N * f_scale
        f2_dy = -b.secondary_shear_y_N * f_scale
        bolt_svg.append(
            f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + f2_dx:.1f}" y2="{by + f2_dy:.1f}" stroke="{c["steel_blue"]}" stroke-width="2.2" marker-end="url(#arrBlu)"/>'
        )
        vx_px = f2_dx
        vy_px = f1_dy + f2_dy
        bolt_svg.append(
            f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx + vx_px:.1f}" y2="{by + vy_px:.1f}" stroke="{c["accent_load"]}" stroke-width="2.8" marker-end="url(#arrRed)"/>'
        )
        bolt_svg.append(
            f'<text x="{bx + vx_px + 8:.1f}" y="{by + vy_px + 4:.1f}" fill="{c["accent_load"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">V={b.resultant_shear_overload_N/1e3:.1f} kN</text>'
        )

    load_x, load_y = pt_px(res.centroid_x_mm + res.eccentricity_x_mm, res.centroid_y_mm)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 540" width="880" height="540">
  <defs>
    <marker id="arrGrn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["secondary_ok"]}"/>
    </marker>
    <marker id="arrBlu" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["steel_blue"]}"/>
    </marker>
    <marker id="arrRed" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["accent_load"]}"/>
    </marker>
    <marker id="arrBlk" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["primary_slate"]}"/>
    </marker>
  </defs>

  <rect width="880" height="540" fill="{c["surface_canvas"]}"/>
  <text x="32" y="34" fill="{c["primary_slate"]}" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700">Eccentric Shear Vector Diagram (Mode B — Combined Tension &amp; Torsion)</text>
  <text x="32" y="54" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="12">Centroid O({res.centroid_x_mm:.0f}, {res.centroid_y_mm:.0f}) mm | Eccentricity ex = {res.eccentricity_x_mm:.0f} mm | Torque T = {res.torque_overload_Nmm/1e6:.2f} kN·m</text>

  <!-- Bracket Front Plate Outline -->
  <rect x="90" y="95" width="340" height="380" fill="{c["surface_panel"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>

  <!-- Centroid O -->
  <circle cx="{ox:.1f}" cy="{oy:.1f}" r="5" fill="{c["primary_slate"]}"/>
  <text x="{ox - 16:.1f}" y="{oy - 8:.1f}" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700">O</text>

  <!-- Eccentric Load P_ov -->
  <line x1="{load_x:.1f}" y1="{load_y - 30:.1f}" x2="{load_x:.1f}" y2="{load_y + 70:.1f}" stroke="{c["primary_slate"]}" stroke-width="2.4" stroke-dasharray="5,3" marker-end="url(#arrBlk)"/>
  <text x="{load_x + 8:.1f}" y="{load_y + 52:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">P_ov={res.overload_N/1e3:.0f} kN</text>
  <line x1="{ox:.1f}" y1="{oy:.1f}" x2="{load_x:.1f}" y2="{oy:.1f}" stroke="{c["neutral_muted"]}" stroke-width="{st["auxiliary"]}" marker-start="url(#arrBlk)" marker-end="url(#arrBlk)"/>
  <text x="{(ox + load_x)/2:.1f}" y="{oy - 8:.1f}" text-anchor="middle" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">ex={res.eccentricity_x_mm:.0f}</text>

  {"".join(bolt_svg)}

  <!-- Right Panel: Sharp 90-deg ISO Specification Table -->
  <rect x="520" y="95" width="330" height="340" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="520" y="95" width="330" height="28" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="534" y="114" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700" letter-spacing="0.4">VECTOR BREAKDOWN &amp; VON MISES</text>

  <line x1="538" y1="146" x2="570" y2="146" stroke="{c["secondary_ok"]}" stroke-width="2.5"/>
  <text x="578" y="150" fill="{c["secondary_ok"]}" font-family="Segoe UI, sans-serif" font-size="12">F' = Primary direct shear (48.0 kN)</text>

  <line x1="538" y1="172" x2="570" y2="172" stroke="{c["steel_blue"]}" stroke-width="2.5"/>
  <text x="578" y="176" fill="{c["steel_blue_dark"]}" font-family="Segoe UI, sans-serif" font-size="12">F'' = Torsional shear (T·r / Σr²)</text>

  <line x1="538" y1="198" x2="570" y2="198" stroke="{c["accent_load"]}" stroke-width="3.0"/>
  <text x="578" y="202" fill="{c["accent_load"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700">V = Resultant (Critical: {res.critical_bolt_label})</text>

  <line x1="538" y1="220" x2="832" y2="220" stroke="{c["border_subtle"]}"/>
  <text x="538" y="244" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">r_D = 180.28 mm | r_E = 200.0 mm</text>
  <text x="538" y="266" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">Σr² = {res.sum_r2_mm2:,.0f} mm²</text>
  <text x="538" y="288" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11">FD (tension)   = {res.mode_a_max_tension_N/1e3:.2f} kN</text>
  <text x="538" y="310" fill="{c["accent_load"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">V_DR (shear)   = {res.mode_b_max_shear_N/1e3:.2f} kN</text>
  <text x="538" y="332" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">F_eq Von Mises = {res.mode_b_eq_vm_force_N/1e3:.2f} kN</text>
  <line x1="538" y1="348" x2="832" y2="348" stroke="{c["border_subtle"]}"/>
  <text x="538" y="372" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">A_req (Sp=650) = {res.mode_b_A_req_mm2:.2f} mm²</text>
  <text x="538" y="394" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">d_req minimum  = {res.mode_b_d_req_mm:.2f} mm</text>
  <text x="538" y="416" fill="{c["secondary_ok"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">Commercial ISO : {res.mode_b_recommended_size} (Class {res.mode_b_recommended_grade})</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path.name
