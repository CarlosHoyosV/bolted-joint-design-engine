"""Parametric sectioned view generator for through-bolt clamped joints (SVG + LaTeX/TikZ -> PDF)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from ..solvers import AxialJointResult
from .palette import COLORS, DRAFTING, STROKES


def _compile_tex_to_pdf(tex_path: Path) -> bool:
    """Compile a standalone .tex file to .pdf using pdflatex."""
    proc = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
        cwd=str(tex_path.parent),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    pdf_path = tex_path.with_suffix(".pdf")
    return proc.returncode == 0 and pdf_path.is_file()


def _build_section_svg(res: AxialJointResult) -> str:
    """Build a crisp, ISO-128-inspired English-first technical SVG sectioned view."""
    c = COLORS
    st = STROKES
    drf = DRAFTING

    d = res.thread.d_mm
    dr = res.thread.dr_mm
    l_grip = res.grip_l_mm
    L = res.bolt_L_mm
    ld = res.unthreaded_ld_mm
    lt = res.threaded_lt_mm
    LT = res.thread_LT_mm
    k_head = res.geom.k_mm
    H_nut = res.geom.H_mm
    s_flat = res.geom.s_mm
    dw = res.geom.dw_mm
    od_w = res.geom.OD_w_mm
    d_hole = res.geom.d_hole_mm

    scale = 6.2
    cx = 245.0
    z0_y = 140.0

    def px(val_mm: float) -> float:
        return val_mm * scale

    washers = [lay for lay in res.layers if lay.is_washer]
    plates = [lay for lay in res.layers if not lay.is_washer]
    tw_top = washers[0].thickness_mm if len(washers) >= 1 else 0.0
    tw_bot = washers[1].thickness_mm if len(washers) >= 2 else 0.0

    plate_half_w = px(max(d * 3.0, 30.0))
    hole_half_w = px(d_hole / 2.0)
    bolt_half_w = px(d / 2.0)
    root_half_w = px(dr / 2.0)
    head_half_w = px(s_flat / 2.0)
    washer_half_w = px(od_w / 2.0)

    head_top_y = z0_y - px(k_head)
    grip_bot_y = z0_y + px(l_grip)
    bolt_tip_y = z0_y + px(L)
    thread_start_y = z0_y + px(ld)
    nut_top_y = grip_bot_y
    nut_bot_y = grip_bot_y + px(H_nut)

    plate_svg_blocks: list[str] = []
    z_cur = tw_top
    for i, p in enumerate(plates):
        py0 = z0_y + px(z_cur)
        ph = px(p.thickness_mm)
        pat_id = "hatchA" if i % 2 == 0 else "hatchB"
        fill_bg = c["fill_plate_a"] if i % 2 == 0 else c["fill_plate_b"]
        plate_svg_blocks.append(
            f'<rect x="{cx - plate_half_w:.1f}" y="{py0:.1f}" width="{plate_half_w - hole_half_w:.1f}" height="{ph:.1f}" fill="{fill_bg}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
        plate_svg_blocks.append(
            f'<rect x="{cx - plate_half_w:.1f}" y="{py0:.1f}" width="{plate_half_w - hole_half_w:.1f}" height="{ph:.1f}" fill="url(#{pat_id})" stroke="none"/>'
        )
        plate_svg_blocks.append(
            f'<rect x="{cx + hole_half_w:.1f}" y="{py0:.1f}" width="{plate_half_w - hole_half_w:.1f}" height="{ph:.1f}" fill="{fill_bg}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
        plate_svg_blocks.append(
            f'<rect x="{cx + hole_half_w:.1f}" y="{py0:.1f}" width="{plate_half_w - hole_half_w:.1f}" height="{ph:.1f}" fill="url(#{pat_id})" stroke="none"/>'
        )
        z_cur += p.thickness_mm

    washer_svg: list[str] = []
    if tw_top > 0:
        wh = px(tw_top)
        washer_svg.append(
            f'<rect x="{cx - washer_half_w:.1f}" y="{z0_y:.1f}" width="{washer_half_w - hole_half_w:.1f}" height="{wh:.1f}" fill="{c["fill_washer"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
        washer_svg.append(
            f'<rect x="{cx + hole_half_w:.1f}" y="{z0_y:.1f}" width="{washer_half_w - hole_half_w:.1f}" height="{wh:.1f}" fill="{c["fill_washer"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
    if tw_bot > 0:
        wh = px(tw_bot)
        wy = grip_bot_y - wh
        washer_svg.append(
            f'<rect x="{cx - washer_half_w:.1f}" y="{wy:.1f}" width="{washer_half_w - hole_half_w:.1f}" height="{wh:.1f}" fill="{c["fill_washer"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )
        washer_svg.append(
            f'<rect x="{cx + hole_half_w:.1f}" y="{wy:.1f}" width="{washer_half_w - hole_half_w:.1f}" height="{wh:.1f}" fill="{c["fill_washer"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>'
        )

    thread_lines: list[str] = []
    step_y = max(px(res.thread.pitch_mm), 4.5)
    ty = thread_start_y + step_y * 0.6
    while ty < bolt_tip_y - 3.0:
        thread_lines.append(
            f'<line x1="{cx - bolt_half_w:.1f}" y1="{ty:.1f}" x2="{cx + bolt_half_w:.1f}" y2="{ty:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}" stroke-opacity="0.75"/>'
        )
        ty += step_y

    dim_x1 = cx + plate_half_w + 34.0
    dim_x2 = cx + plate_half_w + 92.0
    dim_x3 = cx + plate_half_w + 148.0

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 560" width="940" height="560">
  <defs>
    <pattern id="hatchA" width="8" height="8" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="8" stroke="{c["neutral_muted"]}" stroke-width="1.1"/>
    </pattern>
    <pattern id="hatchB" width="8" height="8" patternTransform="rotate(-45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="8" stroke="{c["neutral_muted"]}" stroke-width="1.1"/>
    </pattern>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["primary_slate"]}"/>
    </marker>
    <marker id="loadArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["accent_load"]}"/>
    </marker>
  </defs>

  <rect width="940" height="560" fill="{c["surface_canvas"]}"/>
  <text x="32" y="34" fill="{c["primary_slate"]}" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700">Parametric Sectioned View — Axial Bolted Joint ({res.thread.designation} Class {res.prop_class.code})</text>
  <text x="32" y="54" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="12">ISO 4014 / ISO 4032 / ISO 7089 | Grip l = {l_grip:.1f} mm | Service P = {res.service_load_P_N/1000:.2f} kN | Preload Fi = {res.preload_Fi_N/1000:.2f} kN</text>

  {"".join(plate_svg_blocks)}
  {"".join(washer_svg)}

  <!-- Bolt Head -->
  <rect x="{cx - head_half_w:.1f}" y="{head_top_y:.1f}" width="{2 * head_half_w:.1f}" height="{px(k_head):.1f}" fill="{c["fill_bolt_head"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["structure"]}"/>
  <line x1="{cx - head_half_w * 0.5:.1f}" y1="{head_top_y:.1f}" x2="{cx - head_half_w * 0.5:.1f}" y2="{z0_y:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}"/>
  <line x1="{cx + head_half_w * 0.5:.1f}" y1="{head_top_y:.1f}" x2="{cx + head_half_w * 0.5:.1f}" y2="{z0_y:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}"/>

  <!-- Bolt Shank & Thread -->
  <rect x="{cx - bolt_half_w:.1f}" y="{z0_y:.1f}" width="{2 * bolt_half_w:.1f}" height="{px(L):.1f}" fill="{c["fill_bolt"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["structure"]}"/>
  <line x1="{cx - root_half_w:.1f}" y1="{thread_start_y:.1f}" x2="{cx - root_half_w:.1f}" y2="{bolt_tip_y:.1f}" stroke="{c["steel_blue"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="3,2"/>
  <line x1="{cx + root_half_w:.1f}" y1="{thread_start_y:.1f}" x2="{cx + root_half_w:.1f}" y2="{bolt_tip_y:.1f}" stroke="{c["steel_blue"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="3,2"/>
  {"".join(thread_lines)}

  <!-- Hex Nut -->
  <rect x="{cx - head_half_w:.1f}" y="{nut_top_y:.1f}" width="{2 * head_half_w:.1f}" height="{px(H_nut):.1f}" fill="{c["fill_bolt_head"]}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["structure"]}"/>
  <line x1="{cx - head_half_w * 0.5:.1f}" y1="{nut_top_y:.1f}" x2="{cx - head_half_w * 0.5:.1f}" y2="{nut_bot_y:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}"/>
  <line x1="{cx + head_half_w * 0.5:.1f}" y1="{nut_top_y:.1f}" x2="{cx + head_half_w * 0.5:.1f}" y2="{nut_bot_y:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}"/>

  <!-- Centerline -->
  <line x1="{cx:.1f}" y1="{head_top_y - 24:.1f}" x2="{cx:.1f}" y2="{bolt_tip_y + 24:.1f}" stroke="{c["primary_slate"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="10,4,2,4"/>

  <!-- External Separating Load Vectors -->
  <line x1="{cx - plate_half_w * 0.72:.1f}" y1="{z0_y + 12:.1f}" x2="{cx - plate_half_w * 0.72:.1f}" y2="{z0_y - 42:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["vector"]}" marker-end="url(#loadArrow)"/>
  <text x="{cx - plate_half_w * 0.72 - 14:.1f}" y="{z0_y - 50:.1f}" fill="{c["accent_load"]}" font-family="Segoe UI, sans-serif" font-size="13" font-weight="700">P/2</text>
  <line x1="{cx + plate_half_w * 0.72:.1f}" y1="{z0_y + 12:.1f}" x2="{cx + plate_half_w * 0.72:.1f}" y2="{z0_y - 42:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["vector"]}" marker-end="url(#loadArrow)"/>
  <text x="{cx + plate_half_w * 0.72 - 10:.1f}" y="{z0_y - 50:.1f}" fill="{c["accent_load"]}" font-family="Segoe UI, sans-serif" font-size="13" font-weight="700">P/2</text>

  <line x1="{cx - plate_half_w * 0.72:.1f}" y1="{grip_bot_y - 12:.1f}" x2="{cx - plate_half_w * 0.72:.1f}" y2="{grip_bot_y + 42:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["vector"]}" marker-end="url(#loadArrow)"/>
  <text x="{cx - plate_half_w * 0.72 - 14:.1f}" y="{grip_bot_y + 58:.1f}" fill="{c["accent_load"]}" font-family="Segoe UI, sans-serif" font-size="13" font-weight="700">P/2</text>
  <line x1="{cx + plate_half_w * 0.72:.1f}" y1="{grip_bot_y - 12:.1f}" x2="{cx + plate_half_w * 0.72:.1f}" y2="{grip_bot_y + 42:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["vector"]}" marker-end="url(#loadArrow)"/>
  <text x="{cx + plate_half_w * 0.72 - 10:.1f}" y="{grip_bot_y + 58:.1f}" fill="{c["accent_load"]}" font-family="Segoe UI, sans-serif" font-size="13" font-weight="700">P/2</text>

  <!-- Dimensions -->
  <g stroke="{c["neutral_muted"]}" stroke-width="{st["auxiliary"]}">
    <line x1="{cx + plate_half_w:.1f}" y1="{z0_y:.1f}" x2="{dim_x3 + 8:.1f}" y2="{z0_y:.1f}"/>
    <line x1="{cx + bolt_half_w:.1f}" y1="{thread_start_y:.1f}" x2="{dim_x1 + 8:.1f}" y2="{thread_start_y:.1f}" stroke-dasharray="3,3"/>
    <line x1="{cx + plate_half_w:.1f}" y1="{grip_bot_y:.1f}" x2="{dim_x2 + 8:.1f}" y2="{grip_bot_y:.1f}"/>
    <line x1="{cx + bolt_half_w:.1f}" y1="{bolt_tip_y:.1f}" x2="{dim_x3 + 8:.1f}" y2="{bolt_tip_y:.1f}"/>

    <line x1="{dim_x1:.1f}" y1="{z0_y + 2:.1f}" x2="{dim_x1:.1f}" y2="{thread_start_y - 2:.1f}" marker-start="url(#arrow)" marker-end="url(#arrow)"/>
    <line x1="{dim_x1:.1f}" y1="{thread_start_y + 2:.1f}" x2="{dim_x1:.1f}" y2="{grip_bot_y - 2:.1f}" marker-start="url(#arrow)" marker-end="url(#arrow)"/>
    <line x1="{dim_x2:.1f}" y1="{z0_y + 2:.1f}" x2="{dim_x2:.1f}" y2="{grip_bot_y - 2:.1f}" marker-start="url(#arrow)" marker-end="url(#arrow)"/>
    <line x1="{dim_x3:.1f}" y1="{z0_y + 2:.1f}" x2="{dim_x3:.1f}" y2="{bolt_tip_y - 2:.1f}" marker-start="url(#arrow)" marker-end="url(#arrow)"/>
  </g>

  <text x="{dim_x1 + 6:.1f}" y="{(z0_y + thread_start_y)/2 + 4:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">ld={ld:.1f}</text>
  <text x="{dim_x1 + 6:.1f}" y="{(thread_start_y + grip_bot_y)/2 + 4:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">lt={lt:.1f}</text>
  <text x="{dim_x2 + 6:.1f}" y="{(z0_y + grip_bot_y)/2 + 4:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">l={l_grip:.1f}</text>
  <text x="{dim_x3 + 6:.1f}" y="{(z0_y + bolt_tip_y)/2 + 4:.1f}" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">L={L:.1f}</text>

  <!-- ISO Specification Table (sharp 90-deg corners, clear of L dimension) -->
  <rect x="685" y="95" width="230" height="248" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="685" y="95" width="230" height="28" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="695" y="114" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700" letter-spacing="0.4">JOINT PARAMETERS (SI)</text>
  <text x="695" y="142" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">Bolt</text><text x="905" y="142" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">{res.thread.designation} x {L:.0f}</text>
  <line x1="685" y1="149" x2="915" y2="149" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="164" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">Class</text><text x="905" y="164" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">ISO {res.prop_class.code}</text>
  <line x1="685" y1="171" x2="915" y2="171" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="186" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">At</text><text x="905" y="186" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">{res.thread.At_mm2:.1f} mm²</text>
  <line x1="685" y1="193" x2="915" y2="193" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="208" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">LT</text><text x="905" y="208" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">{LT:.1f} mm</text>
  <line x1="685" y1="215" x2="915" y2="215" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="230" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">dw</text><text x="905" y="230" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">{dw:.1f} mm</text>
  <line x1="685" y1="237" x2="915" y2="237" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="252" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">kb</text><text x="905" y="252" text-anchor="end" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">{res.kb_N_mm/1e3:.2f} MN/m</text>
  <line x1="685" y1="259" x2="915" y2="259" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="274" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">km</text><text x="905" y="274" text-anchor="end" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">{res.km_N_mm/1e3:.2f} MN/m</text>
  <line x1="685" y1="281" x2="915" y2="281" stroke="{c["grid_line"]}" stroke-width="0.8"/>
  <text x="695" y="296" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">Stiffness C</text><text x="905" y="296" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">{res.stiffness_constant_C:.4f}</text>
  <line x1="685" y1="303" x2="915" y2="303" stroke="{drf["panel_border"]}" stroke-width="0.9"/>
  <text x="695" y="324" fill="{c["secondary_ok"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">n_0 = {res.n_0:.2f} | n_p = {res.n_p:.2f}</text>
</svg>
"""


def _build_section_tikz(res: AxialJointResult) -> str:
    """Build standalone LaTeX/TikZ source for publication-grade vector PDF compilation."""
    d = res.thread.d_mm
    dr = res.thread.dr_mm
    l_grip = res.grip_l_mm
    L = res.bolt_L_mm
    ld = res.unthreaded_ld_mm
    lt = res.threaded_lt_mm
    k_head = res.geom.k_mm
    H_nut = res.geom.H_mm
    s_flat = res.geom.s_mm
    od_w = res.geom.OD_w_mm
    d_hole = res.geom.d_hole_mm

    sc = 0.14
    plate_hw = max(d * 3.0, 30.0) * sc
    hole_hw = (d_hole / 2.0) * sc
    bolt_hw = (d / 2.0) * sc
    root_hw = (dr / 2.0) * sc
    head_hw = (s_flat / 2.0) * sc
    wash_hw = (od_w / 2.0) * sc

    washers = [lay for lay in res.layers if lay.is_washer]
    plates = [lay for lay in res.layers if not lay.is_washer]
    tw_top = washers[0].thickness_mm if len(washers) >= 1 else 0.0
    tw_bot = washers[1].thickness_mm if len(washers) >= 2 else 0.0

    plate_cmds: list[str] = []
    z_cur = tw_top
    for i, p in enumerate(plates):
        y0 = -z_cur * sc
        y1 = -(z_cur + p.thickness_mm) * sc
        pat = "north east lines" if i % 2 == 0 else "north west lines"
        plate_cmds.append(
            f"  \\draw[thick, pattern={pat}, pattern color=gray!65] ({-plate_hw:.3f},{y1:.3f}) rectangle ({-hole_hw:.3f},{y0:.3f});"
        )
        plate_cmds.append(
            f"  \\draw[thick, pattern={pat}, pattern color=gray!65] ({hole_hw:.3f},{y1:.3f}) rectangle ({plate_hw:.3f},{y0:.3f});"
        )
        z_cur += p.thickness_mm

    washer_cmds: list[str] = []
    if tw_top > 0:
        wy1 = -tw_top * sc
        washer_cmds.append(f"  \\draw[thick, fill=gray!45] ({-wash_hw:.3f},{wy1:.3f}) rectangle ({-hole_hw:.3f},0);")
        washer_cmds.append(f"  \\draw[thick, fill=gray!45] ({hole_hw:.3f},{wy1:.3f}) rectangle ({wash_hw:.3f},0);")
    if tw_bot > 0:
        wy0 = -(l_grip - tw_bot) * sc
        wy1 = -l_grip * sc
        washer_cmds.append(f"  \\draw[thick, fill=gray!45] ({-wash_hw:.3f},{wy1:.3f}) rectangle ({-hole_hw:.3f},{wy0:.3f});")
        washer_cmds.append(f"  \\draw[thick, fill=gray!45] ({hole_hw:.3f},{wy1:.3f}) rectangle ({wash_hw:.3f},{wy0:.3f});")

    y_head_top = k_head * sc
    y_grip_bot = -l_grip * sc
    y_bolt_tip = -L * sc
    y_thr_start = -ld * sc
    y_nut_bot = -(l_grip + H_nut) * sc

    dx1 = plate_hw + 0.8
    dx2 = plate_hw + 2.2
    dx3 = plate_hw + 3.6

    return f"""\\documentclass[tikz,border=10pt]{{standalone}}
\\usepackage[utf8]{{inputenc}}
\\usepackage{{tikz}}
\\usepackage{{siunitx}}
\\usetikzlibrary{{patterns,arrows.meta,calc}}

\\begin{{document}}
\\begin{{tikzpicture}}[>=Stealth, font=\\small]
  % Hatched Clamped Plates
{chr(10).join(plate_cmds)}
  % ISO 7089 Washers
{chr(10).join(washer_cmds)}

  % ISO 4014 Hex Head
  \\draw[thick, fill=cyan!18] ({-head_hw:.3f},0) rectangle ({head_hw:.3f},{y_head_top:.3f});
  \\draw[thin] ({-head_hw*0.5:.3f},0) -- ({-head_hw*0.5:.3f},{y_head_top:.3f});
  \\draw[thin] ({head_hw*0.5:.3f},0) -- ({head_hw*0.5:.3f},{y_head_top:.3f});

  % Shank and Threaded Zone
  \\draw[thick, fill=cyan!8] ({-bolt_hw:.3f},{y_bolt_tip:.3f}) rectangle ({bolt_hw:.3f},0);
  \\draw[thin, dashed, cyan!70!black] ({-root_hw:.3f},{y_bolt_tip:.3f}) -- ({-root_hw:.3f},{y_thr_start:.3f});
  \\draw[thin, dashed, cyan!70!black] ({root_hw:.3f},{y_bolt_tip:.3f}) -- ({root_hw:.3f},{y_thr_start:.3f});

  % ISO 4032 Hex Nut
  \\draw[thick, fill=cyan!18] ({-head_hw:.3f},{y_nut_bot:.3f}) rectangle ({head_hw:.3f},{y_grip_bot:.3f});
  \\draw[thin] ({-head_hw*0.5:.3f},{y_nut_bot:.3f}) -- ({-head_hw*0.5:.3f},{y_grip_bot:.3f});
  \\draw[thin] ({head_hw*0.5:.3f},{y_nut_bot:.3f}) -- ({head_hw*0.5:.3f},{y_grip_bot:.3f});

  % Centerline
  \\draw[dash dot, thick] (0,{y_bolt_tip - 0.5:.3f}) -- (0,{y_head_top + 0.6:.3f});

  % External Separating Loads P/2
  \\draw[->, very thick, red!75!black] ({-plate_hw*0.7:.3f},{-0.35:.3f}) -- ({-plate_hw*0.7:.3f},{0.95:.3f}) node[above] {{$P/2$}};
  \\draw[->, very thick, red!75!black] ({plate_hw*0.7:.3f},{-0.35:.3f}) -- ({plate_hw*0.7:.3f},{0.95:.3f}) node[above] {{$P/2$}};
  \\draw[->, very thick, red!75!black] ({-plate_hw*0.7:.3f},{y_grip_bot + 0.35:.3f}) -- ({-plate_hw*0.7:.3f},{y_grip_bot - 0.95:.3f}) node[below] {{$P/2$}};
  \\draw[->, very thick, red!75!black] ({plate_hw*0.7:.3f},{y_grip_bot + 0.35:.3f}) -- ({plate_hw*0.7:.3f},{y_grip_bot - 0.95:.3f}) node[below] {{$P/2$}};

  % Dimensions (SI / NOM-008-SE-2021)
  \\draw[thin, gray] ({plate_hw:.3f},0) -- ({dx3 + 0.25:.3f},0);
  \\draw[thin, gray, dashed] ({bolt_hw:.3f},{y_thr_start:.3f}) -- ({dx1 + 0.25:.3f},{y_thr_start:.3f});
  \\draw[thin, gray] ({plate_hw:.3f},{y_grip_bot:.3f}) -- ({dx2 + 0.25:.3f},{y_grip_bot:.3f});
  \\draw[thin, gray] ({bolt_hw:.3f},{y_bolt_tip:.3f}) -- ({dx3 + 0.25:.3f},{y_bolt_tip:.3f});

  \\draw[<->] ({dx1:.3f},0) -- ({dx1:.3f},{y_thr_start:.3f}) node[midway, right] {{$l_d = \\SI{{{ld:.1f}}}{{\\milli\\meter}}$}};
  \\draw[<->] ({dx1:.3f},{y_thr_start:.3f}) -- ({dx1:.3f},{y_grip_bot:.3f}) node[midway, right] {{$l_t = \\SI{{{lt:.1f}}}{{\\milli\\meter}}$}};
  \\draw[<->] ({dx2:.3f},0) -- ({dx2:.3f},{y_grip_bot:.3f}) node[midway, right] {{$l = \\SI{{{l_grip:.1f}}}{{\\milli\\meter}}$}};
  \\draw[<->] ({dx3:.3f},0) -- ({dx3:.3f},{y_bolt_tip:.3f}) node[midway, right] {{$L = \\SI{{{L:.1f}}}{{\\milli\\meter}}$}};
\\end{{tikzpicture}}
\\end{{document}}
"""


def generate_section_view_diagrams(
    res: AxialJointResult, out_dir: Path, compile_pdf: bool = True
) -> dict[str, str]:
    """Write SVG + LaTeX/TikZ section view and optionally compile PDF."""
    out_dir.mkdir(parents=True, exist_ok=True)
    svg_path = out_dir / "section_view.svg"
    tex_path = out_dir / "section_view.tex"

    svg_path.write_text(_build_section_svg(res), encoding="utf-8")
    tex_path.write_text(_build_section_tikz(res), encoding="utf-8")
    pdf_name = tex_path.with_suffix(".pdf").name
    if compile_pdf:
        pdf_ok = _compile_tex_to_pdf(tex_path)
        if not pdf_ok:
            raise RuntimeError(f"pdflatex failed to compile {tex_path}")

    return {
        "svg": svg_path.name,
        "tex": tex_path.name,
        "pdf": pdf_name,
    }
