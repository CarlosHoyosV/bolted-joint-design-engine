"""ISO 4014 hex bolts, ISO 4032 hex nuts, and ISO 7089 plain washer geometry."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class BoltGeometry:
    """Standard metric fastener envelope dimensions (mm)."""

    size_key: str
    d_mm: float
    s_mm: float          # Hex width across flats (ISO 4014 / ISO 4032)
    k_mm: float          # Bolt head height (ISO 4014)
    H_mm: float          # Nut height (ISO 4032)
    t_w_mm: float        # Plain washer thickness (ISO 7089)
    OD_w_mm: float       # Plain washer outer diameter (ISO 7089)
    d_hole_mm: float     # Normal clearance hole diameter (ISO 273 medium)

    @property
    def dw_mm(self) -> float:
        """Effective washer-face bearing diameter under bolt head / nut (1.5 * d)."""
        return 1.5 * self.d_mm

    @property
    def e_hex_mm(self) -> float:
        """Hexagon circumscribed circle diameter across corners: 2 * s / sqrt(3)."""
        return 2.0 * self.s_mm / math.sqrt(3.0)


ISO_GEOMETRY_TABLE: dict[str, BoltGeometry] = {
    "M6": BoltGeometry("M6", 6.0, 10.0, 4.0, 5.2, 1.6, 12.0, 6.6),
    "M8": BoltGeometry("M8", 8.0, 13.0, 5.3, 6.8, 1.6, 16.0, 9.0),
    "M10": BoltGeometry("M10", 10.0, 16.0, 6.4, 8.4, 2.0, 20.0, 11.0),
    "M12": BoltGeometry("M12", 12.0, 18.0, 7.5, 10.8, 2.5, 24.0, 13.5),
    "M14": BoltGeometry("M14", 14.0, 21.0, 8.8, 12.8, 2.5, 28.0, 15.5),
    "M16": BoltGeometry("M16", 16.0, 24.0, 10.0, 14.8, 3.0, 30.0, 17.5),
    "M20": BoltGeometry("M20", 20.0, 30.0, 12.5, 18.0, 3.0, 37.0, 22.0),
    "M24": BoltGeometry("M24", 24.0, 36.0, 15.0, 21.5, 4.0, 44.0, 26.0),
}

STANDARD_LENGTHS_MM: tuple[float, ...] = (
    20.0, 25.0, 30.0, 35.0, 40.0, 45.0, 50.0, 55.0,
    60.0, 65.0, 70.0, 75.0, 80.0, 90.0, 100.0, 110.0,
    120.0, 130.0, 140.0, 150.0, 160.0,
)


def get_bolt_geometry(size_key: str) -> BoltGeometry:
    """Return BoltGeometry by size key (e.g. 'M10')."""
    normalized = size_key.strip().upper().split("X")[0]
    if normalized not in ISO_GEOMETRY_TABLE:
        raise KeyError(f"Unsupported ISO geometry '{size_key}'. Available: {list(ISO_GEOMETRY_TABLE)}")
    return ISO_GEOMETRY_TABLE[normalized]


def select_standard_length_mm(min_length_mm: float) -> float:
    """Snap required minimum bolt length to the next standard ISO 4014 length."""
    for length in STANDARD_LENGTHS_MM:
        if length >= min_length_mm - 1e-9:
            return length
    return STANDARD_LENGTHS_MM[-1]


def compute_thread_length_mm(d_mm: float, L_mm: float) -> float:
    """ISO 4014 standard thread length LT (mm), capped at nominal length L."""
    if L_mm <= 125.0:
        lt = 2.0 * d_mm + 6.0
    elif L_mm <= 200.0:
        lt = 2.0 * d_mm + 12.0
    else:
        lt = 2.0 * d_mm + 25.0
    return min(lt, L_mm)


def estimate_assembly_mass_g(
    geom: BoltGeometry,
    L_mm: float,
    washer_count: int = 2,
    density_kg_m3: float = 7850.0,
) -> float:
    """Estimate mass of 1 hex bolt + 1 hex nut + washers in grams."""
    hex_area_mm2 = (math.sqrt(3.0) / 2.0) * (geom.s_mm ** 2)
    head_vol_mm3 = hex_area_mm2 * geom.k_mm
    shank_vol_mm3 = (math.pi * (geom.d_mm ** 2) / 4.0) * L_mm * 0.92
    nut_vol_mm3 = (hex_area_mm2 - math.pi * (geom.d_mm ** 2) / 4.0) * geom.H_mm
    washer_vol_mm3 = (
        washer_count
        * (math.pi / 4.0)
        * (geom.OD_w_mm ** 2 - geom.d_hole_mm ** 2)
        * geom.t_w_mm
    )
    total_vol_m3 = (head_vol_mm3 + shank_vol_mm3 + nut_vol_mm3 + washer_vol_mm3) * 1e-9
    return round(total_vol_m3 * density_kg_m3 * 1000.0, 2)
