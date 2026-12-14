"""Common engineering materials for clamped joint members (SI / NOM-008-SE-2021)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EngineeringMaterial:
    """Isotropic linear-elastic material properties."""

    key: str
    name: str
    E_MPa: float
    nu: float
    Sy_MPa: float
    density_kg_m3: float
    hatch_angle_deg: float = 45.0


ENGINEERING_MATERIALS: dict[str, EngineeringMaterial] = {
    "AISI_1020_STEEL": EngineeringMaterial(
        key="AISI_1020_STEEL",
        name="AISI 1020 Carbon Steel",
        E_MPa=207000.0,
        nu=0.29,
        Sy_MPa=350.0,
        density_kg_m3=7850.0,
        hatch_angle_deg=45.0,
    ),
    "AISI_A36_STEEL": EngineeringMaterial(
        key="AISI_A36_STEEL",
        name="AISI A36 Structural Steel",
        E_MPa=200000.0,
        nu=0.26,
        Sy_MPa=250.0,
        density_kg_m3=7850.0,
        hatch_angle_deg=45.0,
    ),
    "GRAY_CAST_IRON_G25": EngineeringMaterial(
        key="GRAY_CAST_IRON_G25",
        name="ASTM A48 Class 25 Gray Cast Iron",
        E_MPa=100000.0,
        nu=0.21,
        Sy_MPa=170.0,
        density_kg_m3=7200.0,
        hatch_angle_deg=-45.0,
    ),
    "AL_6061_T6": EngineeringMaterial(
        key="AL_6061_T6",
        name="Aluminum 6061-T6",
        E_MPa=70000.0,
        nu=0.33,
        Sy_MPa=276.0,
        density_kg_m3=2700.0,
        hatch_angle_deg=-45.0,
    ),
    "COMPRESSED_FIBER_GASKET": EngineeringMaterial(
        key="COMPRESSED_FIBER_GASKET",
        name="Compressed Fiber Gasket",
        E_MPa=500.0,
        nu=0.35,
        Sy_MPa=40.0,
        density_kg_m3=1800.0,
        hatch_angle_deg=0.0,
    ),
}


def get_material(key: str) -> EngineeringMaterial:
    """Return EngineeringMaterial by key."""
    if key not in ENGINEERING_MATERIALS:
        raise KeyError(f"Unknown material '{key}'. Available: {list(ENGINEERING_MATERIALS)}")
    return ENGINEERING_MATERIALS[key]
