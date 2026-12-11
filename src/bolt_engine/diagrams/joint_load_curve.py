"""Original English-first SVG generator for bolted-joint load & separation curve."""

from __future__ import annotations

from pathlib import Path

from .palette import COLORS, DRAFTING, STROKES


def generate_joint_load_curve_svg(
    Fi_N: float,
    C_analytical: float,
    curve_points: list[dict],
    out_path: Path,
    service_P_N: float = 4500.0,
    overload_P_N: float = 18000.0,
) -> str:
    """Plot Fb(P) and Fm(P) comparing Analytical Shigley/Juvinall vs Nonlinear Contact FEA."""
    c = COLORS
    st = STROKES
    drf = DRAFTING
    out_path.parent.mkdir(parents=True, exist_ok=True)

    W, H = 860, 500
    ml, mr, mt, mb = 85, 225, 75, 70
    pw = W - ml - mr
    ph = H - mt - mb

    max_p_kn = 28.0
    max_f_kn = 30.0

    def x_px(p_kn: float) -> float:
        return ml + (p_kn / max_p_kn) * pw

    def y_px(f_kn: float) -> float:
        return mt + ph - (f_kn / max_f_kn) * ph

    fi_kn = Fi_N / 1000.0
    p_sep_kn = fi_kn / (1.0 - C_analytical)

    fb_sep_kn = fi_kn + C_analytical * p_sep_kn
    ana_fb_pts = f"{x_px(0):.1f},{y_px(fi_kn):.1f} {x_px(p_sep_kn):.1f},{y_px(fb_sep_kn):.1f} {x_px(max_p_kn):.1f},{y_px(max_p_kn):.1f}"
    ana_fm_pts = f"{x_px(0):.1f},{y_px(fi_kn):.1f} {x_px(p_sep_kn):.1f},{y_px(0):.1f} {x_px(max_p_kn):.1f},{y_px(0):.1f}"

    fea_fb_coords = [(pt["P_N"] / 1000.0, pt["Fb_N"] / 1000.0) for pt in curve_points]
    fea_fm_coords = [(pt["P_N"] / 1000.0, pt["Fm_contact_N"] / 1000.0) for pt in curve_points]

    fea_fb_pts = " ".join(f"{x_px(pxv):.1f},{y_px(pyv):.1f}" for pxv, pyv in fea_fb_coords)
    fea_fm_pts = " ".join(f"{x_px(pxv):.1f},{y_px(pyv):.1f}" for pxv, pyv in fea_fm_coords)

    fea_fb_dots = "".join(
        f'<circle cx="{x_px(pxv):.1f}" cy="{y_px(pyv):.1f}" r="4.5" fill="{c["steel_blue_dark"]}" stroke="{c["surface_canvas"]}" stroke-width="1.3"/>'
        for pxv, pyv in fea_fb_coords
    )
    fea_fm_dots = "".join(
        f'<rect x="{x_px(pxv)-4:.1f}" y="{y_px(pyv)-4:.1f}" width="8" height="8" fill="{c["warning_amber"]}" stroke="{c["surface_canvas"]}" stroke-width="1.2"/>'
        for pxv, pyv in fea_fm_coords
    )

    grid_lines: list[str] = []
    for gv in range(0, 29, 4):
        gx = x_px(float(gv))
        grid_lines.append(f'<line x1="{gx:.1f}" y1="{mt}" x2="{gx:.1f}" y2="{mt+ph}" stroke="{c["grid_line"]}" stroke-width="1"/>')
        grid_lines.append(f'<text x="{gx:.1f}" y="{mt+ph+20}" text-anchor="middle" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">{gv}</text>')
    for gv in range(0, 31, 5):
        gy = y_px(float(gv))
        grid_lines.append(f'<line x1="{ml}" y1="{gy:.1f}" x2="{ml+pw}" y2="{gy:.1f}" stroke="{c["grid_line"]}" stroke-width="1"/>')
        grid_lines.append(f'<text x="{ml-10}" y="{gy+4:.1f}" text-anchor="end" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">{gv}</text>')

    p_serv_kn = service_P_N / 1000.0
    p_over_kn = overload_P_N / 1000.0

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <rect width="{W}" height="{H}" fill="{c["surface_canvas"]}"/>
  <text x="32" y="34" fill="{c["primary_slate"]}" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700">Joint Force vs. External Load — Analytical vs. Nonlinear Contact FEA</text>
  <text x="32" y="54" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="12">M10x1.5 Class 5.8 | Fi = {fi_kn:.2f} kN | C_ana = {C_analytical:.4f} | P_sep(ana) = {p_sep_kn:.2f} kN</text>

  {"".join(grid_lines)}

  <!-- Axes -->
  <line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>
  <line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>
  <text x="{ml + pw/2:.1f}" y="{H - 18}" text-anchor="middle" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="13" font-weight="600">External Axial Load per Bolt, P (kN)</text>
  <text x="24" y="{mt + ph/2:.1f}" text-anchor="middle" transform="rotate(-90 24 {mt + ph/2:.1f})" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="13" font-weight="600">Internal Force, Fb / Fm (kN)</text>

  <!-- Reference vertical markers -->
  <line x1="{x_px(p_serv_kn):.1f}" y1="{mt}" x2="{x_px(p_serv_kn):.1f}" y2="{mt+ph}" stroke="{c["secondary_ok"]}" stroke-width="{st["medium"]}" stroke-dasharray="5,4"/>
  <text x="{x_px(p_serv_kn)+4:.1f}" y="{mt+16}" fill="{c["secondary_ok"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">P_serv={p_serv_kn:.1f} kN</text>

  <line x1="{x_px(p_over_kn):.1f}" y1="{mt}" x2="{x_px(p_over_kn):.1f}" y2="{mt+ph}" stroke="{c["neutral_muted"]}" stroke-width="{st["medium"]}" stroke-dasharray="5,4"/>
  <text x="{x_px(p_over_kn)-4:.1f}" y="{mt+16}" text-anchor="end" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">4x={p_over_kn:.0f} kN</text>

  <line x1="{x_px(p_sep_kn):.1f}" y1="{mt}" x2="{x_px(p_sep_kn):.1f}" y2="{mt+ph}" stroke="{c["accent_load"]}" stroke-width="{st["medium"]}" stroke-dasharray="3,3"/>
  <text x="{x_px(p_sep_kn)+4:.1f}" y="{mt+34}" fill="{c["accent_load"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">P_sep={p_sep_kn:.1f}</text>

  <!-- Analytical Curves (dashed) -->
  <polyline points="{ana_fb_pts}" fill="none" stroke="{c["steel_blue"]}" stroke-width="{st["structure"]}" stroke-dasharray="7,4"/>
  <polyline points="{ana_fm_pts}" fill="none" stroke="{c["warning_amber"]}" stroke-width="{st["structure"]}" stroke-dasharray="7,4"/>

  <!-- Nonlinear Contact FEA Curves (solid + double-encoded markers) -->
  <polyline points="{fea_fb_pts}" fill="none" stroke="{c["steel_blue_dark"]}" stroke-width="{st["vector"]}"/>
  <polyline points="{fea_fm_pts}" fill="none" stroke="{c["warning_amber"]}" stroke-width="{st["vector"]}"/>
  {fea_fb_dots}
  {fea_fm_dots}

  <!-- ISO Legend Table (sharp 90-deg corners) -->
  <rect x="{ml+pw+16}" y="{mt}" width="195" height="190" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="{ml+pw+16}" y="{mt}" width="195" height="28" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="{ml+pw+28}" y="{mt+19}" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700" letter-spacing="0.4">LEGEND</text>

  <line x1="{ml+pw+28}" y1="{mt+46}" x2="{ml+pw+56}" y2="{mt+46}" stroke="{c["steel_blue"]}" stroke-width="2" stroke-dasharray="6,3"/>
  <text x="{ml+pw+64}" y="{mt+50}" fill="{c["neutral_muted"]}" font-family="Segoe UI, sans-serif" font-size="11">Fb Analytical (Bolt)</text>

  <line x1="{ml+pw+28}" y1="{mt+74}" x2="{ml+pw+56}" y2="{mt+74}" stroke="{c["steel_blue_dark"]}" stroke-width="2.4"/>
  <circle cx="{ml+pw+42}" cy="{mt+74}" r="4" fill="{c["steel_blue_dark"]}"/>
  <text x="{ml+pw+64}" y="{mt+78}" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="11" font-weight="600">Fb Contact FEA</text>

  <line x1="{ml+pw+28}" y1="{mt+106}" x2="{ml+pw+56}" y2="{mt+106}" stroke="{c["warning_amber"]}" stroke-width="2" stroke-dasharray="6,3"/>
  <text x="{ml+pw+64}" y="{mt+110}" fill="{c["neutral_muted"]}" font-family="Segoe UI, sans-serif" font-size="11">Fm Analytical (Plates)</text>

  <line x1="{ml+pw+28}" y1="{mt+134}" x2="{ml+pw+56}" y2="{mt+134}" stroke="{c["warning_amber"]}" stroke-width="2.4"/>
  <rect x="{ml+pw+38}" y="{mt+130}" width="8" height="8" fill="{c["warning_amber"]}"/>
  <text x="{ml+pw+64}" y="{mt+138}" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="11" font-weight="600">Fm Contact FEA</text>

  <text x="{ml+pw+28}" y="{mt+170}" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="10">CalculiX C3D10 + Contact</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")
    return out_path.name
