"""Original CIELAB-verified SVG generators for Case 03 (Fatigue Pressure Flange)."""

from __future__ import annotations

import math
from pathlib import Path

from ..solvers.fatigue_flange import FatigueFlangeStudyResult
from .palette import COLORS, DRAFTING, STROKES


def generate_goodman_diagram_svg(study: FatigueFlangeStudyResult, out_path: Path) -> str:
    """Plot Haigh (sigma_m vs sigma_a) diagram: Goodman, Gerber, ASME-Elliptic, Langer & operating points."""
    c = COLORS
    st = STROKES
    drf = DRAFTING
    out_path.parent.mkdir(parents=True, exist_ok=True)

    base = study.baseline_metal
    gask = study.soft_gasket
    unpr = study.unpreloaded
    pc = base.axial.prop_class
    Se = pc.Se_MPa
    Sp = pc.Sp_MPa
    Sut = pc.Sut_MPa

    W, H = 900, 540
    ml, mr, mt, mb = 85, 250, 75, 70
    pw = W - ml - mr
    ph = H - mt - mb

    max_sm = 900.0
    max_sa = 220.0

    def x_px(sm: float) -> float:
        return ml + (sm / max_sm) * pw

    def y_px(sa: float) -> float:
        return mt + ph - (sa / max_sa) * ph

    # Grid
    grid: list[str] = []
    for sm in range(0, 901, 150):
        xp = x_px(sm)
        grid.append(f'<line x1="{xp:.1f}" y1="{mt}" x2="{xp:.1f}" y2="{mt+ph}" stroke="{c["grid_line"]}" stroke-width="1"/>')
        grid.append(f'<text x="{xp:.1f}" y="{mt+ph+22}" font-size="11" text-anchor="middle" fill="{c["neutral_muted"]}">{sm}</text>')
    for sa in range(0, 221, 40):
        yp = y_px(sa)
        grid.append(f'<line x1="{ml}" y1="{yp:.1f}" x2="{ml+pw}" y2="{yp:.1f}" stroke="{c["grid_line"]}" stroke-width="1"/>')
        grid.append(f'<text x="{ml-10}" y="{yp+4:.1f}" font-size="11" text-anchor="end" fill="{c["neutral_muted"]}">{sa}</text>')

    # 1. Modified Goodman line: (0, Se) -> (Sut, 0)
    goodman_pts = f"{x_px(0):.1f},{y_px(Se):.1f} {x_px(Sut):.1f},{y_px(0):.1f}"

    # 2. Gerber curve: sa = Se * (1 - (sm / Sut)^2)
    gerber_coords = []
    for i in range(41):
        sm = Sut * i / 40.0
        sa = Se * (1.0 - (sm / Sut) ** 2)
        gerber_coords.append(f"{x_px(sm):.1f},{y_px(sa):.1f}")
    gerber_pts = " ".join(gerber_coords)

    # 3. ASME-Elliptic curve: (sa/Se)^2 + (sm/Sp)^2 = 1
    asme_coords = []
    for i in range(41):
        sm = Sp * i / 40.0
        sa = Se * math.sqrt(max(1.0 - (sm / Sp) ** 2, 0.0))
        asme_coords.append(f"{x_px(sm):.1f},{y_px(sa):.1f}")
    asme_pts = " ".join(asme_coords)

    # 4. Langer static yield line: sm + sa = Sp -> (0, Sp) clipped to y=max_sa -> (Sp - max_sa, max_sa) to (Sp, 0)
    sm_clip = max(Sp - max_sa, 0.0)
    sa_clip = min(Sp, max_sa)
    langer_pts = f"{x_px(sm_clip):.1f},{y_px(sa_clip):.1f} {x_px(Sp):.1f},{y_px(0):.1f}"

    # Load lines:
    # Preloaded load line: from (sigma_i, 0) slope 1 (sa = sm - sigma_i) up to intersection with Goodman
    si = base.sigma_i_MPa
    sm_int = (Se * Sut + si * Sut) / (Sut + Se)
    sa_int = sm_int - si
    preload_line = f"{x_px(si):.1f},{y_px(0):.1f} {x_px(sm_int):.1f},{y_px(sa_int):.1f}"

    # Unpreloaded load line: from (0, 0) slope 1 (sa = sm) up to Goodman
    sm_unp_int = (Se * Sut) / (Sut + Se)
    unp_line = f"{x_px(0):.1f},{y_px(0):.1f} {x_px(sm_unp_int):.1f},{y_px(sm_unp_int):.1f}"

    # Operating points
    pts_svg = (
        # Metal-to-metal (circle)
        f'<circle cx="{x_px(base.sigma_m_MPa):.1f}" cy="{y_px(base.sigma_a_MPa):.1f}" r="6" '
        f'fill="{c["secondary_ok"]}" stroke="{c["surface_canvas"]}" stroke-width="1.5"/>'
        f'<text x="{x_px(base.sigma_m_MPa)+10:.1f}" y="{y_px(base.sigma_a_MPa)+4:.1f}" font-size="11" font-weight="bold" fill="{c["secondary_ok"]}">'
        f'Metal-to-Metal (n_f={base.nf_goodman:.2f})</text>'
        # Soft gasket (square)
        f'<rect x="{x_px(gask.sigma_m_MPa)-5.5:.1f}" y="{y_px(gask.sigma_a_MPa)-5.5:.1f}" width="11" height="11" '
        f'fill="{c["warning_amber"]}" stroke="{c["surface_canvas"]}" stroke-width="1.5"/>'
        f'<text x="{x_px(gask.sigma_m_MPa)+10:.1f}" y="{y_px(gask.sigma_a_MPa)-8:.1f}" font-size="11" font-weight="bold" fill="{c["warning_amber"]}">'
        f'Soft Gasket (n_f={gask.nf_goodman:.2f})</text>'
        # Unpreloaded (diamond)
        f'<polygon points="{x_px(unpr.sigma_m_MPa):.1f},{y_px(unpr.sigma_a_MPa)-7:.1f} '
        f'{x_px(unpr.sigma_m_MPa)+7:.1f},{y_px(unpr.sigma_a_MPa):.1f} '
        f'{x_px(unpr.sigma_m_MPa):.1f},{y_px(unpr.sigma_a_MPa)+7:.1f} '
        f'{x_px(unpr.sigma_m_MPa)-7:.1f},{y_px(unpr.sigma_a_MPa):.1f}" '
        f'fill="{c["accent_load"]}" stroke="{c["surface_canvas"]}" stroke-width="1.5"/>'
        f'<text x="{x_px(unpr.sigma_m_MPa)+10:.1f}" y="{y_px(unpr.sigma_a_MPa)+4:.1f}" font-size="11" font-weight="bold" fill="{c["accent_load"]}">'
        f'Unpreloaded Ki=0 (n_f={unpr.nf_goodman:.2f})</text>'
    )

    lx = ml + pw + 18
    lw = 216
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial, sans-serif">
  <rect width="{W}" height="{H}" fill="{c["surface_canvas"]}"/>
  <text x="{ml}" y="32" font-size="17" font-weight="bold" fill="{c["primary_slate"]}">Haigh Fatigue Diagram — M12 × 1.75 Class 8.8 (SI / NOM-008-SE-2021)</text>
  <text x="{ml}" y="52" font-size="12" fill="{c["neutral_muted"]}">Se = {Se:.0f} MPa · Sp = {Sp:.0f} MPa · Sut = {Sut:.0f} MPa · Fi = {base.axial.preload_Fi_N/1e3:.2f} kN (Ki = 0.75)</text>

  {"".join(grid)}
  <rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="none" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>

  <!-- Failure Envelopes -->
  <polyline fill="none" stroke="{c["steel_blue"]}" stroke-width="{st["medium"]}" stroke-dasharray="7,4" points="{gerber_pts}"/>
  <polyline fill="none" stroke="{c["secondary_ok"]}" stroke-width="{st["medium"]}" stroke-dasharray="3,3" points="{asme_pts}"/>
  <polyline fill="none" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}" points="{goodman_pts}"/>
  <polyline fill="none" stroke="{c["accent_load"]}" stroke-width="{st["medium"]}" stroke-dasharray="10,4,2,4" points="{langer_pts}"/>

  <!-- Load Lines -->
  <polyline fill="none" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="4,3" points="{preload_line}"/>
  <polyline fill="none" stroke="{c["neutral_muted"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="4,3" points="{unp_line}"/>

  <!-- Operating Points -->
  {pts_svg}

  <!-- Axes Labels -->
  <text x="{ml + pw/2:.1f}" y="{H - 18}" font-size="12" font-weight="bold" text-anchor="middle" fill="{c["primary_slate"]}">Mean Bolt Stress σ_m (MPa)</text>
  <text x="24" y="{mt + ph/2:.1f}" font-size="12" font-weight="bold" text-anchor="middle" fill="{c["primary_slate"]}" transform="rotate(-90 24 {mt + ph/2:.1f})">Alternating Bolt Stress σ_a (MPa)</text>

  <!-- ISO Spec Legend Panel -->
  <rect x="{lx}" y="{mt}" width="{lw}" height="325" rx="{drf["panel_radius"]}" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="{lx}" y="{mt}" width="{lw}" height="28" rx="{drf["panel_radius"]}" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="{lx+10}" y="{mt+19}" font-size="11" font-weight="bold" fill="{c["primary_slate"]}">CRITERIA &amp; OPERATING STATES</text>

  <line x1="{lx+12}" y1="{mt+48}" x2="{lx+42}" y2="{mt+48}" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}"/>
  <text x="{lx+50}" y="{mt+52}" font-size="11" fill="{c["primary_slate"]}">Modified Goodman</text>

  <line x1="{lx+12}" y1="{mt+72}" x2="{lx+42}" y2="{mt+72}" stroke="{c["steel_blue"]}" stroke-width="{st["medium"]}" stroke-dasharray="7,4"/>
  <text x="{lx+50}" y="{mt+76}" font-size="11" fill="{c["primary_slate"]}">Gerber Parabola</text>

  <line x1="{lx+12}" y1="{mt+96}" x2="{lx+42}" y2="{mt+96}" stroke="{c["secondary_ok"]}" stroke-width="{st["medium"]}" stroke-dasharray="3,3"/>
  <text x="{lx+50}" y="{mt+100}" font-size="11" fill="{c["primary_slate"]}">ASME-Elliptic</text>

  <line x1="{lx+12}" y1="{mt+120}" x2="{lx+42}" y2="{mt+120}" stroke="{c["accent_load"]}" stroke-width="{st["medium"]}" stroke-dasharray="10,4,2,4"/>
  <text x="{lx+50}" y="{mt+124}" font-size="11" fill="{c["primary_slate"]}">Langer Proof Yield</text>

  <line x1="{lx+10}" y1="{mt+142}" x2="{lx+lw-10}" y2="{mt+142}" stroke="{c["border_subtle"]}" stroke-width="1"/>
  <text x="{lx+12}" y="{mt+162}" font-size="10.5" font-weight="bold" fill="{c["primary_slate"]}">1. Metal-to-Metal (Ki=0.75)</text>
  <text x="{lx+12}" y="{mt+177}" font-size="10.5" fill="{c["secondary_ok"]}">σa={base.sigma_a_MPa:.1f}, σm={base.sigma_m_MPa:.1f} MPa</text>
  <text x="{lx+12}" y="{mt+192}" font-size="10.5" fill="{c["neutral_muted"]}">n_f={base.nf_goodman:.2f} | n_p={base.np_langer:.2f} | n_0={base.n0_separation:.2f}</text>

  <text x="{lx+12}" y="{mt+218}" font-size="10.5" font-weight="bold" fill="{c["primary_slate"]}">2. Soft Gasket (2 mm)</text>
  <text x="{lx+12}" y="{mt+233}" font-size="10.5" fill="{c["warning_amber"]}">σa={gask.sigma_a_MPa:.1f}, σm={gask.sigma_m_MPa:.1f} MPa</text>
  <text x="{lx+12}" y="{mt+248}" font-size="10.5" fill="{c["neutral_muted"]}">C={gask.C_effective:.3f} | n_f={gask.nf_goodman:.2f}</text>

  <text x="{lx+12}" y="{mt+274}" font-size="10.5" font-weight="bold" fill="{c["primary_slate"]}">3. Unpreloaded (Ki=0)</text>
  <text x="{lx+12}" y="{mt+289}" font-size="10.5" fill="{c["accent_load"]}">σa=σm={unpr.sigma_a_MPa:.1f} MPa</text>
  <text x="{lx+12}" y="{mt+304}" font-size="10.5" fill="{c["neutral_muted"]}">C_eff=1.00 | n_f={unpr.nf_goodman:.2f} (sep.)</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return str(out_path)


def generate_flange_section_svg(study: FatigueFlangeStudyResult, out_path: Path) -> str:
    """Plot parametric cross-section of the multi-material pressure-cylinder flange & Rotscher cones."""
    c = COLORS
    st = STROKES
    drf = DRAFTING
    out_path.parent.mkdir(parents=True, exist_ok=True)

    W, H = 900, 520
    # Coordinate mapping: radial r from 0..115 mm mapped to x, axial z mapped to y
    # Let's draw symmetric full cross-section: r in [-115, +115] mm
    cx = 340.0
    scale = 2.35  # px per mm
    z0_px = 310.0  # contact plane z = 22.5 mm

    def rx_px(r_mm: float) -> float:
        return cx + r_mm * scale

    def zy_px(z_from_interface_mm: float) -> float:
        # positive upward
        return z0_px - z_from_interface_mm * scale

    Ri = study.bore_Di_mm / 2.0        # 60 mm
    Rcyl = Ri + study.wall_thickness_mm  # 72 mm
    Rbc = study.bolt_circle_Dbc_mm / 2.0  # 88 mm
    Ro = study.flange_od_Do_mm / 2.0   # 108 mm
    t_cov = 20.0
    t_flg = 20.0
    t_w = 2.5

    # Draw right & left halves of cover (z=0..20) and cast iron cylinder+flange (z=-55..0)
    # Cover plate: z in [0, +20], r in [-Ro, +Ro] with bore holes at +-Rbc (r_hole = 6.75 mm)
    hole_r = 6.75

    def cover_rect(r_a: float, r_b: float) -> str:
        x1, x2 = rx_px(r_a), rx_px(r_b)
        y_top, y_bot = zy_px(t_cov), zy_px(0.0)
        return f'<rect x="{x1:.1f}" y="{y_top:.1f}" width="{x2-x1:.1f}" height="{y_bot-y_top:.1f}" fill="{c["fill_plate_a"]}" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}"/>'

    def flange_poly(sign: int) -> str:
        # Cast iron flange (top 20mm out to Ro) + cylinder wall (down to z=-55, Ri..Rcyl)
        pts_mm = [
            (sign * Ri, 0.0),
            (sign * (Rbc - hole_r), 0.0),
            (sign * (Rbc - hole_r), -t_flg),
            (sign * Rcyl, -t_flg),
            (sign * Rcyl, -55.0),
            (sign * Ri, -55.0),
        ]
        p_str = " ".join(f"{rx_px(rm):.1f},{zy_px(zm):.1f}" for rm, zm in pts_mm)
        # Outer flange ring beyond hole
        outer_x1 = rx_px(min(sign * (Rbc + hole_r), sign * Ro))
        outer_x2 = rx_px(max(sign * (Rbc + hole_r), sign * Ro))
        oy_top, oy_bot = zy_px(0.0), zy_px(-t_flg)
        return (
            f'<polygon points="{p_str}" fill="{c["fill_plate_b"]}" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}"/>'
            f'<rect x="{outer_x1:.1f}" y="{oy_top:.1f}" width="{outer_x2-outer_x1:.1f}" height="{oy_bot-oy_top:.1f}" '
            f'fill="{c["fill_plate_b"]}" stroke="{c["primary_slate"]}" stroke-width="{st["structure"]}"/>'
        )

    # Bolts & Washers at r = -Rbc and +Rbc
    bolts_svg: list[str] = []
    for sign in (-1.0, 1.0):
        bx = sign * Rbc
        # Top washer (z=20..22.5), Bottom washer (z=-22.5..-20)
        wx1, wx2 = rx_px(bx - 12.0), rx_px(bx + 12.0)
        bolts_svg.append(
            f'<rect x="{wx1:.1f}" y="{zy_px(t_cov + t_w):.1f}" width="{wx2-wx1:.1f}" height="{t_w*scale:.1f}" '
            f'fill="{c["fill_washer"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
        bolts_svg.append(
            f'<rect x="{wx1:.1f}" y="{zy_px(-t_flg):.1f}" width="{wx2-wx1:.1f}" height="{t_w*scale:.1f}" '
            f'fill="{c["fill_washer"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
        # Bolt shank (d=12 -> r=6) z=-32.5..22.5
        sx1, sx2 = rx_px(bx - 6.0), rx_px(bx + 6.0)
        bolts_svg.append(
            f'<rect x="{sx1:.1f}" y="{zy_px(t_cov + t_w):.1f}" width="{sx2-sx1:.1f}" height="{(t_cov + t_flg + 2*t_w + 10.0)*scale:.1f}" '
            f'fill="{c["fill_bolt"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>'
        )
        # Bolt head (s=18 -> r=9, k=7.5)
        hx1, hx2 = rx_px(bx - 9.0), rx_px(bx + 9.0)
        bolts_svg.append(
            f'<rect x="{hx1:.1f}" y="{zy_px(t_cov + t_w + 7.5):.1f}" width="{hx2-hx1:.1f}" height="{7.5*scale:.1f}" '
            f'fill="{c["fill_bolt_head"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>'
        )
        # Nut (s=18 -> r=9, H=10.8)
        bolts_svg.append(
            f'<rect x="{hx1:.1f}" y="{zy_px(-t_flg - t_w):.1f}" width="{hx2-hx1:.1f}" height="{10.8*scale:.1f}" '
            f'fill="{c["fill_bolt_head"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>'
        )

    # Rotscher 30-degree cone on right bolt
    dw_r = 9.0
    tan30 = math.tan(math.radians(30.0))
    r_mid = dw_r + 22.5 * tan30
    cone_pts_top = (
        f"{rx_px(Rbc - dw_r):.1f},{zy_px(t_cov + t_w):.1f} "
        f"{rx_px(Rbc + dw_r):.1f},{zy_px(t_cov + t_w):.1f} "
        f"{rx_px(Rbc + r_mid):.1f},{zy_px(0.0):.1f} "
        f"{rx_px(Rbc - r_mid):.1f},{zy_px(0.0):.1f}"
    )
    cone_pts_bot = (
        f"{rx_px(Rbc - r_mid):.1f},{zy_px(0.0):.1f} "
        f"{rx_px(Rbc + r_mid):.1f},{zy_px(0.0):.1f} "
        f"{rx_px(Rbc + dw_r):.1f},{zy_px(-t_flg - t_w):.1f} "
        f"{rx_px(Rbc - dw_r):.1f},{zy_px(-t_flg - t_w):.1f}"
    )

    # Pressure arrows inside cylinder bore
    arrows: list[str] = []
    for ax_r in (-40.0, -20.0, 0.0, 20.0, 40.0):
        x_a = rx_px(ax_r)
        y_s = zy_px(-28.0)
        y_e = zy_px(-3.0)
        arrows.append(
            f'<line x1="{x_a:.1f}" y1="{y_s:.1f}" x2="{x_a:.1f}" y2="{y_e:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["vector"]}"/>'
        )
        arrows.append(
            f'<polygon points="{x_a:.1f},{y_e-2:.1f} {x_a-4:.1f},{y_e+7:.1f} {x_a+4:.1f},{y_e+7:.1f}" fill="{c["accent_load"]}"/>'
        )

    lx = 620
    lw = 260
    base = study.baseline_metal
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial, sans-serif">
  <rect width="{W}" height="{H}" fill="{c["surface_canvas"]}"/>
  <text x="40" y="34" font-size="17" font-weight="bold" fill="{c["primary_slate"]}">Multi-Material Pressure Flange Cross-Section (8× M12 × 1.75 Class 8.8)</text>
  <text x="40" y="54" font-size="12" fill="{c["neutral_muted"]}">AISI 1020 Steel Cover (E=207 GPa) + ASTM A48 Class 25 Gray Cast Iron Cylinder (E=100 GPa)</text>

  <!-- Centerline -->
  <line x1="{cx:.1f}" y1="80" x2="{cx:.1f}" y2="475" stroke="{c["neutral_muted"]}" stroke-width="1" stroke-dasharray="10,4,2,4"/>

  <!-- Cover Plate -->
  {cover_rect(-Ro, -Rbc - hole_r)}
  {cover_rect(-Rbc + hole_r, Rbc - hole_r)}
  {cover_rect(Rbc + hole_r, Ro)}

  <!-- Cast Iron Cylinder + Flange -->
  {flange_poly(-1)}
  {flange_poly(1)}

  <!-- Rotscher Cones -->
  <polygon points="{cone_pts_top}" fill="{c["steel_blue"]}" fill-opacity="0.14" stroke="{c["steel_blue_dark"]}" stroke-width="1.2" stroke-dasharray="5,3"/>
  <polygon points="{cone_pts_bot}" fill="{c["steel_blue"]}" fill-opacity="0.14" stroke="{c["steel_blue_dark"]}" stroke-width="1.2" stroke-dasharray="5,3"/>

  <!-- Bolts & Washers -->
  {"".join(bolts_svg)}

  <!-- Cyclic Pressure Arrows -->
  {"".join(arrows)}
  <text x="{cx:.1f}" y="{zy_px(-40.0):.1f}" font-size="12" font-weight="bold" text-anchor="middle" fill="{c["accent_load"]}">p(t) = 0..10.0 MPa</text>
  <text x="{cx:.1f}" y="{zy_px(-53.0):.1f}" font-size="11" text-anchor="middle" fill="{c["accent_load"]}">P_max = 113.10 kN total (14.14 kN/bolt)</text>

  <!-- Key Dimensions -->
  <line x1="{rx_px(-Ri):.1f}" y1="458" x2="{rx_px(Ri):.1f}" y2="458" stroke="{c["primary_slate"]}" stroke-width="1.1"/>
  <text x="{cx:.1f}" y="473" font-size="11" font-weight="bold" text-anchor="middle" fill="{c["primary_slate"]}">Di = 120 mm</text>

  <line x1="{rx_px(-Rbc):.1f}" y1="155" x2="{rx_px(Rbc):.1f}" y2="155" stroke="{c["steel_blue_dark"]}" stroke-width="1.1"/>
  <text x="{cx:.1f}" y="148" font-size="11" font-weight="bold" text-anchor="middle" fill="{c["steel_blue_dark"]}">Dbc = 176 mm (8× Ø13.5 bores)</text>

  <line x1="{rx_px(-Ro):.1f}" y1="125" x2="{rx_px(Ro):.1f}" y2="125" stroke="{c["primary_slate"]}" stroke-width="1.1"/>
  <text x="{cx:.1f}" y="118" font-size="11" font-weight="bold" text-anchor="middle" fill="{c["primary_slate"]}">Do = 216 mm</text>

  <!-- Spec Table -->
  <rect x="{lx}" y="95" width="{lw}" height="350" rx="{drf["panel_radius"]}" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="{lx}" y="95" width="{lw}" height="28" rx="{drf["panel_radius"]}" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="{lx+10}" y="114" font-size="11" font-weight="bold" fill="{c["primary_slate"]}">STACK &amp; STIFFNESS SPEC</text>

  <text x="{lx+12}" y="144" font-size="11" font-weight="bold" fill="{c["primary_slate"]}">Clamped Stack (l = {base.axial.grip_l_mm:.1f} mm):</text>
  <text x="{lx+12}" y="162" font-size="10.5" fill="{c["neutral_muted"]}">• Top Washer ISO 7089: 2.5 mm</text>
  <text x="{lx+12}" y="179" font-size="10.5" fill="{c["neutral_muted"]}">• AISI 1020 Cover: 20.0 mm (207 GPa)</text>
  <text x="{lx+12}" y="196" font-size="10.5" fill="{c["neutral_muted"]}">• Cast Iron Flange: 20.0 mm (100 GPa)</text>
  <text x="{lx+12}" y="213" font-size="10.5" fill="{c["neutral_muted"]}">• Bottom Washer ISO 7089: 2.5 mm</text>

  <line x1="{lx+10}" y1="228" x2="{lx+lw-10}" y2="228" stroke="{c["border_subtle"]}" stroke-width="1"/>
  <text x="{lx+12}" y="248" font-size="11" font-weight="bold" fill="{c["primary_slate"]}">Rotscher 30° &amp; Bolt Stiffness:</text>
  <text x="{lx+12}" y="266" font-size="10.5" fill="{c["steel_blue_dark"]}">• k_b = {base.axial.kb_N_mm/1e3:.2f} MN/m (L = 60 mm)</text>
  <text x="{lx+12}" y="283" font-size="10.5" fill="{c["steel_blue_dark"]}">• k_m = {base.axial.km_N_mm/1e3:.2f} MN/m</text>
  <text x="{lx+12}" y="300" font-size="10.5" font-weight="bold" fill="{c["primary_slate"]}">• Stiffness ratio C = {base.C_effective:.4f}</text>

  <line x1="{lx+10}" y1="315" x2="{lx+lw-10}" y2="315" stroke="{c["border_subtle"]}" stroke-width="1"/>
  <text x="{lx+12}" y="335" font-size="11" font-weight="bold" fill="{c["primary_slate"]}">Tightening &amp; Margins (8× M12):</text>
  <text x="{lx+12}" y="353" font-size="10.5" fill="{c["neutral_muted"]}">• Preload F_i = {base.axial.preload_Fi_N/1e3:.2f} kN (75% Sp)</text>
  <text x="{lx+12}" y="370" font-size="10.5" fill="{c["neutral_muted"]}">• Torque T = {base.axial.torque_T_Nm:.2f} N·m (K=0.20)</text>
  <text x="{lx+12}" y="387" font-size="10.5" fill="{c["secondary_ok"]}">• n_f (Goodman) = {base.nf_goodman:.2f}</text>
  <text x="{lx+12}" y="404" font-size="10.5" fill="{c["secondary_ok"]}">• n_p (Langer) = {base.np_langer:.2f}</text>
  <text x="{lx+12}" y="421" font-size="10.5" fill="{c["secondary_ok"]}">• n_0 (Separation) = {base.n0_separation:.2f}</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return str(out_path)


def generate_preload_sweep_svg(study: FatigueFlangeStudyResult, out_path: Path) -> str:
    """Plot safety factors (n_f, n_p, n_0) vs preload ratio Ki showing separation and gasket collapse."""
    c = COLORS
    st = STROKES
    drf = DRAFTING
    out_path.parent.mkdir(parents=True, exist_ok=True)

    W, H = 900, 500
    ml, mr, mt, mb = 80, 235, 75, 70
    pw = W - ml - mr
    ph = H - mt - mb

    max_ki = 0.95
    max_sf = 5.0

    def x_px(ki: float) -> float:
        return ml + (ki / max_ki) * pw

    def y_px(sf: float) -> float:
        return mt + ph - (min(sf, max_sf) / max_sf) * ph

    grid: list[str] = []
    for ki_t in (0.0, 0.2, 0.4, 0.6, 0.75, 0.9):
        xp = x_px(ki_t)
        grid.append(f'<line x1="{xp:.1f}" y1="{mt}" x2="{xp:.1f}" y2="{mt+ph}" stroke="{c["grid_line"]}" stroke-width="1"/>')
        grid.append(f'<text x="{xp:.1f}" y="{mt+ph+22}" font-size="11" text-anchor="middle" fill="{c["neutral_muted"]}">{ki_t:.2f}</text>')
    for sf_t in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0):
        yp = y_px(sf_t)
        grid.append(f'<line x1="{ml}" y1="{yp:.1f}" x2="{ml+pw}" y2="{yp:.1f}" stroke="{c["grid_line"]}" stroke-width="1"/>')
        grid.append(f'<text x="{ml-10}" y="{yp+4:.1f}" font-size="11" text-anchor="end" fill="{c["neutral_muted"]}">{sf_t:.1f}</text>')

    pts = study.preload_sweep
    nf_poly = " ".join(f"{x_px(p.Ki):.1f},{y_px(p.nf_goodman):.1f}" for p in pts)
    np_poly = " ".join(f"{x_px(p.Ki):.1f},{y_px(p.np_langer):.1f}" for p in pts)
    n0_poly = " ".join(f"{x_px(p.Ki):.1f},{y_px(p.n0_separation):.1f}" for p in pts)

    dots_nf = "".join(
        f'<circle cx="{x_px(p.Ki):.1f}" cy="{y_px(p.nf_goodman):.1f}" r="4.5" fill="{c["steel_blue_dark"]}" stroke="{c["surface_canvas"]}" stroke-width="1.2"/>'
        for p in pts
    )
    dots_n0 = "".join(
        f'<rect x="{x_px(p.Ki)-4:.1f}" y="{y_px(p.n0_separation)-4:.1f}" width="8" height="8" fill="{c["secondary_ok"]}" stroke="{c["surface_canvas"]}" stroke-width="1.2"/>'
        for p in pts
    )

    # Separation zone shading: Ki where n0 < 1.0 (approx Ki < 0.215)
    sep_x = x_px(0.215)
    gask = study.soft_gasket

    lx = ml + pw + 18
    lw = 200
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial, sans-serif">
  <rect width="{W}" height="{H}" fill="{c["surface_canvas"]}"/>
  <text x="{ml}" y="32" font-size="17" font-weight="bold" fill="{c["primary_slate"]}">Preload Ratio (Ki) Sensitivity — Fatigue, Yield &amp; Separation</text>
  <text x="{ml}" y="52" font-size="12" fill="{c["neutral_muted"]}">M12 × 1.75 Class 8.8 · P_max = 14.14 kN/bolt · Metal-to-Metal vs. Soft Gasket</text>

  <!-- Separation Risk Zone -->
  <rect x="{ml}" y="{mt}" width="{sep_x - ml:.1f}" height="{ph}" fill="{c["accent_load"]}" fill-opacity="0.08"/>
  <text x="{(ml + sep_x)/2:.1f}" y="{mt+20}" font-size="10" font-weight="bold" text-anchor="middle" fill="{c["accent_load"]}">Flange</text>
  <text x="{(ml + sep_x)/2:.1f}" y="{mt+33}" font-size="10" font-weight="bold" text-anchor="middle" fill="{c["accent_load"]}">Separates</text>

  {"".join(grid)}
  <rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="none" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>

  <!-- Unity threshold -->
  <line x1="{ml}" y1="{y_px(1.0):.1f}" x2="{ml+pw}" y2="{y_px(1.0):.1f}" stroke="{c["accent_load"]}" stroke-width="1.2" stroke-dasharray="4,4"/>
  <text x="{ml+pw-6}" y="{y_px(1.0)-5:.1f}" font-size="10" text-anchor="end" fill="{c["accent_load"]}">Failure / Separation Limit (n = 1.0)</text>

  <!-- Target Ki = 0.75 vertical line -->
  <line x1="{x_px(0.75):.1f}" y1="{mt}" x2="{x_px(0.75):.1f}" y2="{mt+ph}" stroke="{c["primary_slate"]}" stroke-width="1.2" stroke-dasharray="6,3"/>

  <!-- Curves -->
  <polyline fill="none" stroke="{c["steel_blue_dark"]}" stroke-width="{st["structure"]}" points="{nf_poly}"/>
  <polyline fill="none" stroke="{c["secondary_ok"]}" stroke-width="{st["medium"]}" stroke-dasharray="7,4" points="{n0_poly}"/>
  <polyline fill="none" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}" stroke-dasharray="3,3" points="{np_poly}"/>
  {dots_nf}
  {dots_n0}

  <!-- Soft Gasket Collapse Marker at Ki=0.75 -->
  <polygon points="{x_px(0.75):.1f},{y_px(gask.nf_goodman)-7:.1f} {x_px(0.75)+7:.1f},{y_px(gask.nf_goodman):.1f} {x_px(0.75):.1f},{y_px(gask.nf_goodman)+7:.1f} {x_px(0.75)-7:.1f},{y_px(gask.nf_goodman):.1f}"
           fill="{c["warning_amber"]}" stroke="{c["surface_canvas"]}" stroke-width="1.5"/>
  <text x="{x_px(0.75)-12:.1f}" y="{y_px(gask.nf_goodman)-10:.1f}" font-size="10.5" font-weight="bold" text-anchor="end" fill="{c["warning_amber"]}">Soft Gasket n_f={gask.nf_goodman:.2f}</text>

  <text x="{ml + pw/2:.1f}" y="{H - 18}" font-size="12" font-weight="bold" text-anchor="middle" fill="{c["primary_slate"]}">Preload Ratio Ki = Fi / (Sp · At)</text>
  <text x="24" y="{mt + ph/2:.1f}" font-size="12" font-weight="bold" text-anchor="middle" fill="{c["primary_slate"]}" transform="rotate(-90 24 {mt + ph/2:.1f})">Safety Factor (n)</text>

  <!-- Legend -->
  <rect x="{lx}" y="{mt}" width="{lw}" height="210" rx="{drf["panel_radius"]}" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="{lx}" y="{mt}" width="{lw}" height="28" rx="{drf["panel_radius"]}" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="{lx+10}" y="{mt+19}" font-size="11" font-weight="bold" fill="{c["primary_slate"]}">SAFETY FACTORS</text>

  <line x1="{lx+12}" y1="{mt+50}" x2="{lx+42}" y2="{mt+50}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["structure"]}"/>
  <circle cx="{lx+27}" cy="{mt+50}" r="4" fill="{c["steel_blue_dark"]}"/>
  <text x="{lx+50}" y="{mt+54}" font-size="11" fill="{c["primary_slate"]}">n_f (Goodman)</text>

  <line x1="{lx+12}" y1="{mt+80}" x2="{lx+42}" y2="{mt+80}" stroke="{c["secondary_ok"]}" stroke-width="{st["medium"]}" stroke-dasharray="7,4"/>
  <rect x="{lx+23}" y="{mt+76}" width="8" height="8" fill="{c["secondary_ok"]}"/>
  <text x="{lx+50}" y="{mt+84}" font-size="11" fill="{c["primary_slate"]}">n_0 (Separation)</text>

  <line x1="{lx+12}" y1="{mt+110}" x2="{lx+42}" y2="{mt+110}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}" stroke-dasharray="3,3"/>
  <text x="{lx+50}" y="{mt+114}" font-size="11" fill="{c["primary_slate"]}">n_p (Langer Yield)</text>

  <line x1="{lx+10}" y1="{mt+132}" x2="{lx+lw-10}" y2="{mt+132}" stroke="{c["border_subtle"]}" stroke-width="1"/>
  <text x="{lx+12}" y="{mt+152}" font-size="10.5" font-weight="bold" fill="{c["primary_slate"]}">Optimal Ki = 0.75:</text>
  <text x="{lx+12}" y="{mt+169}" font-size="10.5" fill="{c["steel_blue_dark"]}">n_f={study.baseline_metal.nf_goodman:.2f} | n_0={study.baseline_metal.n0_separation:.2f}</text>
  <text x="{lx+12}" y="{mt+186}" font-size="10.5" fill="{c["warning_amber"]}">Gasket: n_f={gask.nf_goodman:.2f}</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return str(out_path)
