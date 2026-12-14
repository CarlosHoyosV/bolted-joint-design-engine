"""Original vector diagram generators (SVG + LaTeX/TikZ -> PDF) with CIELAB-verified palette."""

from .eccentric_shear import generate_bracket_fbd_svg, generate_eccentric_shear_vectors_svg
from .fatigue_diagrams import (
    generate_flange_section_svg,
    generate_goodman_diagram_svg,
    generate_preload_sweep_svg,
)
from .joint_load_curve import generate_joint_load_curve_svg
from .palette import COLORS, STROKES, hex_to_cielab_L, load_palette
from .pressure_cone import generate_pressure_cone_diagrams
from .section_view import generate_section_view_diagrams

__all__ = [
    "COLORS",
    "STROKES",
    "load_palette",
    "hex_to_cielab_L",
    "generate_section_view_diagrams",
    "generate_pressure_cone_diagrams",
    "generate_joint_load_curve_svg",
    "generate_bracket_fbd_svg",
    "generate_eccentric_shear_vectors_svg",
    "generate_goodman_diagram_svg",
    "generate_flange_section_svg",
    "generate_preload_sweep_svg",
]
