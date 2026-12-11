"""Parametric Rotscher 30-deg pressure-cone diagram generator (SVG + LaTeX/TikZ -> PDF)."""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

from ..solvers import AxialJointResult
from .palette import COLORS, DRAFTING, STROKES


def _compile_tex_to_pdf(tex_path: Path) -> bool:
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


def _build_pressure_cone_svg(res: AxialJointResult) -> str:
    """Build original English-first SVG illustrating symmetric Rotscher 30-degree frusta."""
    c = COLORS
    st = STROKES
    drf = DRAFTING

    d = res.thread.d_mm
    dw = res.geom.dw_mm
    l_grip = res.grip_l_mm
    d_mid = dw + l_grip * math.tan(math.radians(30.0))

    scale = 7.2
    cx = 235.0
    z0_y = 110.0

    def px(v: float) -> float:
        return v * scale

    outer_hw = px(max(d_mid * 0.85, 32.0))
    bolt_hw = px(d / 2.0)
    dw_hw = px(dw / 2.0)
    mid_hw = px(d_mid / 2.0)
    grip_bot_y = z0_y + px(l_grip)
    mid_y = z0_y + px(l_grip / 2.0)

    frusta_polys: list[str] = []
    for f in res.frusta:
        y_top = z0_y + px(f.z_start_mm)
        y_bot = z0_y + px(f.z_end_mm)
        if f.half == "upper":
            r_top = px(f.D_small_mm / 2.0)
            r_bot = px(f.D_large_mm / 2.0)
        else:
            r_top = px(f.D_large_mm / 2.0)
            r_bot = px(f.D_small_mm / 2.0)

        fill = c["fill_bolt_head"] if f.half == "upper" else c["fill_bolt"]
        if "Washer" in f.layer_name:
            fill = c["fill_washer"]

        frusta_polys.append(
            f'<polygon points="{cx - r_top:.1f},{y_top:.1f} {cx - bolt_hw:.1f},{y_top:.1f} '
            f'{cx - bolt_hw:.1f},{y_bot:.1f} {cx - r_bot:.1f},{y_bot:.1f}" '
            f'fill="{fill}" fill-opacity="0.78" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>'
        )
        frusta_polys.append(
            f'<polygon points="{cx + bolt_hw:.1f},{y_top:.1f} {cx + r_top:.1f},{y_top:.1f} '
            f'{cx + r_bot:.1f},{y_bot:.1f} {cx + bolt_hw:.1f},{y_bot:.1f}" '
            f'fill="{fill}" fill-opacity="0.78" stroke="{c["steel_blue_dark"]}" stroke-width="{st["medium"]}"/>'
        )

    layer_lines: list[str] = []
    z_cur = 0.0
    for lay in res.layers:
        z_cur += lay.thickness_mm
        ly = z0_y + px(z_cur)
        layer_lines.append(
            f'<line x1="{cx - outer_hw:.1f}" y1="{ly:.1f}" x2="{cx + outer_hw:.1f}" y2="{ly:.1f}" stroke="{c["neutral_muted"]}" stroke-width="{st["auxiliary"]}"/>'
        )

    k_rows: list[str] = []
    y_txt = 144
    for f in res.frusta:
        k_mn = f.stiffness_N_mm / 1000.0
        k_rows.append(
            f'<text x="545" y="{y_txt}" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">'
            f'k{f.index} ({f.half[0].upper()}, t={f.thickness_mm:.1f})</text>'
            f'<text x="860" y="{y_txt}" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">{k_mn:,.1f} MN/m</text>'
        )
        y_txt += 22

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 500" width="900" height="500">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="{c["primary_slate"]}"/>
    </marker>
  </defs>

  <rect width="900" height="500" fill="{c["surface_canvas"]}"/>
  <text x="32" y="34" fill="{c["primary_slate"]}" font-family="Segoe UI, Arial, sans-serif" font-size="17" font-weight="700">Rotscher Pressure Cone Model (α = 30°) — Member Stiffness km</text>
  <text x="32" y="54" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="12">Symmetric Frusta (Shigley Eq. 8-20) | dw = {dw:.1f} mm | D_mid = {d_mid:.2f} mm | km = {res.km_N_mm/1e3:.2f} MN/m</text>

  <!-- Clamped Member Envelope -->
  <rect x="{cx - outer_hw:.1f}" y="{z0_y:.1f}" width="{2 * outer_hw:.1f}" height="{px(l_grip):.1f}" fill="{c["surface_panel"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>
  {"".join(layer_lines)}

  <!-- Pressure Cone Frusta -->
  {"".join(frusta_polys)}

  <!-- Center Bore -->
  <rect x="{cx - bolt_hw:.1f}" y="{z0_y:.1f}" width="{2 * bolt_hw:.1f}" height="{px(l_grip):.1f}" fill="{c["surface_canvas"]}" stroke="{c["primary_slate"]}" stroke-width="{st["medium"]}"/>

  <!-- Midplane l/2 -->
  <line x1="{cx - outer_hw - 16:.1f}" y1="{mid_y:.1f}" x2="{cx + outer_hw + 16:.1f}" y2="{mid_y:.1f}" stroke="{c["accent_load"]}" stroke-width="{st["medium"]}" stroke-dasharray="6,4"/>
  <text x="{cx - outer_hw - 12:.1f}" y="{mid_y - 6:.1f}" fill="{c["accent_load"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">Midplane l/2</text>

  <!-- Centerline -->
  <line x1="{cx:.1f}" y1="{z0_y - 25:.1f}" x2="{cx:.1f}" y2="{grip_bot_y + 25:.1f}" stroke="{c["primary_slate"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="10,4,2,4"/>

  <!-- Dimensions -->
  <line x1="{cx - dw_hw:.1f}" y1="{z0_y - 18:.1f}" x2="{cx + dw_hw:.1f}" y2="{z0_y - 18:.1f}" stroke="{c["primary_slate"]}" stroke-width="{st["auxiliary"]}" marker-start="url(#arr)" marker-end="url(#arr)"/>
  <text x="{cx - 32:.1f}" y="{z0_y - 24:.1f}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">dw = {dw:.1f} mm</text>

  <line x1="{cx - mid_hw:.1f}" y1="{grip_bot_y + 22:.1f}" x2="{cx + mid_hw:.1f}" y2="{grip_bot_y + 22:.1f}" stroke="{c["steel_blue_dark"]}" stroke-width="{st["auxiliary"]}" marker-start="url(#arr)" marker-end="url(#arr)"/>
  <text x="{cx - 46:.1f}" y="{grip_bot_y + 38:.1f}" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">D_mid = {d_mid:.2f} mm</text>

  <line x1="{cx + dw_hw:.1f}" y1="{z0_y:.1f}" x2="{cx + dw_hw:.1f}" y2="{z0_y + 52:.1f}" stroke="{c["primary_slate"]}" stroke-width="{st["auxiliary"]}" stroke-dasharray="3,2"/>
  <text x="{cx + dw_hw + 6:.1f}" y="{z0_y + 42:.1f}" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="11" font-weight="700">α = 30°</text>

  <!-- ISO Stiffness Breakdown Table (sharp 90-deg corners) -->
  <rect x="535" y="95" width="335" height="{max(len(res.frusta) * 22 + 125, 220)}" fill="{drf["panel_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <rect x="535" y="95" width="335" height="28" fill="{drf["panel_header_bg"]}" stroke="{drf["panel_border"]}" stroke-width="{drf["panel_border_width"]}"/>
  <text x="545" y="114" fill="{c["primary_slate"]}" font-family="Segoe UI, sans-serif" font-size="12" font-weight="700" letter-spacing="0.4">SERIES STIFFNESS BREAKDOWN</text>
  {"".join(k_rows)}
  <line x1="535" y1="{y_txt + 2}" x2="870" y2="{y_txt + 2}" stroke="{drf["panel_border"]}" stroke-width="0.9"/>
  <text x="545" y="{y_txt + 24}" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">km (Rotscher 30°)</text><text x="860" y="{y_txt + 24}" text-anchor="end" fill="{c["steel_blue_dark"]}" font-family="Consolas, monospace" font-size="12" font-weight="700">{res.km_N_mm/1e3:.2f} MN/m</text>
  <text x="545" y="{y_txt + 46}" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">km (Juvinall Ac)</text><text x="860" y="{y_txt + 46}" text-anchor="end" fill="{c["neutral_muted"]}" font-family="Consolas, monospace" font-size="11">{res.km_juvinall_N_mm/1e3:.2f} MN/m</text>
  <text x="545" y="{y_txt + 68}" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">kb (Bolt)</text><text x="860" y="{y_txt + 68}" text-anchor="end" fill="{c["primary_slate"]}" font-family="Consolas, monospace" font-size="11">{res.kb_N_mm/1e3:.2f} MN/m</text>
</svg>
"""


def _build_pressure_cone_tikz(res: AxialJointResult) -> str:
    """Build standalone LaTeX/TikZ source for the Rotscher 30-deg pressure cone."""
    d = res.thread.d_mm
    dw = res.geom.dw_mm
    l_grip = res.grip_l_mm
    d_mid = dw + l_grip * math.tan(math.radians(30.0))

    sc = 0.16
    outer_hw = max(d_mid * 0.85, 32.0) * sc
    bolt_hw = (d / 2.0) * sc
    dw_hw = (dw / 2.0) * sc
    mid_hw = (d_mid / 2.0) * sc
    y_bot = -l_grip * sc
    y_mid = -(l_grip / 2.0) * sc

    frusta_cmds: list[str] = []
    for f in res.frusta:
        y0 = -f.z_start_mm * sc
        y1 = -f.z_end_mm * sc
        if f.half == "upper":
            r0 = (f.D_small_mm / 2.0) * sc
            r1 = (f.D_large_mm / 2.0) * sc
            col = "cyan!22"
        else:
            r0 = (f.D_large_mm / 2.0) * sc
            r1 = (f.D_small_mm / 2.0) * sc
            col = "blue!15"
        frusta_cmds.append(
            f"  \\filldraw[fill={col}, draw=cyan!60!black, thick] ({-r0:.3f},{y0:.3f}) -- ({-bolt_hw:.3f},{y0:.3f}) -- ({-bolt_hw:.3f},{y1:.3f}) -- ({-r1:.3f},{y1:.3f}) -- cycle;"
        )
        frusta_cmds.append(
            f"  \\filldraw[fill={col}, draw=cyan!60!black, thick] ({bolt_hw:.3f},{y0:.3f}) -- ({r0:.3f},{y0:.3f}) -- ({r1:.3f},{y1:.3f}) -- ({bolt_hw:.3f},{y1:.3f}) -- cycle;"
        )

    return f"""\\documentclass[tikz,border=10pt]{{standalone}}
\\usepackage[utf8]{{inputenc}}
\\usepackage{{tikz}}
\\usepackage{{siunitx}}
\\usetikzlibrary{{arrows.meta}}

\\begin{{document}}
\\begin{{tikzpicture}}[>=Stealth, font=\\small]
  % Clamped Member Block
  \\draw[thick, fill=gray!8] ({-outer_hw:.3f},{y_bot:.3f}) rectangle ({outer_hw:.3f},0);

  % Rotscher Pressure-Cone Frusta (30 deg)
{chr(10).join(frusta_cmds)}

  % Center Bore
  \\draw[thick, fill=white] ({-bolt_hw:.3f},{y_bot:.3f}) rectangle ({bolt_hw:.3f},0);

  % Midplane and Centerline
  \\draw[dashed, red!75!black, thick] ({-outer_hw - 0.5:.3f},{y_mid:.3f}) -- ({outer_hw + 0.5:.3f},{y_mid:.3f}) node[right] {{$l/2$}};
  \\draw[dash dot, thick] (0,{y_bot - 0.5:.3f}) -- (0,0.6);

  % Principal Dimensions
  \\draw[<->] ({-dw_hw:.3f},0.45) -- ({dw_hw:.3f},0.45) node[midway, above] {{$d_w = \\SI{{{dw:.1f}}}{{\\milli\\meter}}$}};
  \\draw[<->] ({-mid_hw:.3f},{y_bot - 0.45:.3f}) -- ({mid_hw:.3f},{y_bot - 0.45:.3f}) node[midway, below] {{$D_{{\\text{{mid}}}} = \\SI{{{d_mid:.2f}}}{{\\milli\\meter}}$}};
  \\draw[thin, dashed] ({dw_hw:.3f},0) -- ({dw_hw:.3f},-1.2);
  \\node[right, cyan!60!black] at ({dw_hw + 0.15:.3f},-0.9) {{$\\alpha = \\SI{{30}}{{\\degree}}$}};
\\end{{tikzpicture}}
\\end{{document}}
"""


def generate_pressure_cone_diagrams(
    res: AxialJointResult, out_dir: Path, compile_pdf: bool = True
) -> dict[str, str]:
    """Write SVG + LaTeX/TikZ Rotscher 30-deg pressure cone diagram and optionally compile PDF."""
    out_dir.mkdir(parents=True, exist_ok=True)
    svg_path = out_dir / "pressure_cone.svg"
    tex_path = out_dir / "pressure_cone.tex"

    svg_path.write_text(_build_pressure_cone_svg(res), encoding="utf-8")
    tex_path.write_text(_build_pressure_cone_tikz(res), encoding="utf-8")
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
