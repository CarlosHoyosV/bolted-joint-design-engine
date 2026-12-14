"""ISO 898-1 mechanical property classes for carbon and alloy steel fasteners."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ISOPropertyClass:
    """ISO 898-1 property class specification."""

    code: str
    d_min_mm: float
    d_max_mm: float
    Sp_MPa: float
    Sy_MPa: float
    Sut_MPa: float
    E_MPa: float
    Se_MPa: float
    cost_index: float
    description: str

    def is_valid_for_diameter(self, d_mm: float) -> bool:
        """Check whether this property class is standardized for nominal diameter d_mm."""
        return self.d_min_mm <= d_mm <= self.d_max_mm


ISO_PROPERTY_CLASSES: dict[str, ISOPropertyClass] = {
    "4.6": ISOPropertyClass(
        code="4.6",
        d_min_mm=5.0,
        d_max_mm=36.0,
        Sp_MPa=225.0,
        Sy_MPa=240.0,
        Sut_MPa=400.0,
        E_MPa=207000.0,
        Se_MPa=68.0,
        cost_index=1.00,
        description="Low/medium carbon steel, general non-critical structural joints",
    ),
    "5.8": ISOPropertyClass(
        code="5.8",
        d_min_mm=5.0,
        d_max_mm=24.0,
        Sp_MPa=380.0,
        Sy_MPa=420.0,
        Sut_MPa=520.0,
        E_MPa=207000.0,
        Se_MPa=88.0,
        cost_index=1.15,
        description="Cold-worked low/medium carbon steel, economical static machinery joints",
    ),
    "8.8": ISOPropertyClass(
        code="8.8",
        d_min_mm=6.0,
        d_max_mm=36.0,
        Sp_MPa=600.0,
        Sy_MPa=660.0,
        Sut_MPa=830.0,
        E_MPa=207000.0,
        Se_MPa=129.0,
        cost_index=1.45,
        description="Quenched & tempered medium carbon steel, standard high-strength structural",
    ),
    "9.8": ISOPropertyClass(
        code="9.8",
        d_min_mm=5.0,
        d_max_mm=16.0,
        Sp_MPa=650.0,
        Sy_MPa=720.0,
        Sut_MPa=900.0,
        E_MPa=207000.0,
        Se_MPa=140.0,
        cost_index=1.60,
        description="Quenched & tempered medium carbon steel (up to M16)",
    ),
    "10.9": ISOPropertyClass(
        code="10.9",
        d_min_mm=6.0,
        d_max_mm=36.0,
        Sp_MPa=830.0,
        Sy_MPa=940.0,
        Sut_MPa=1040.0,
        E_MPa=207000.0,
        Se_MPa=162.0,
        cost_index=1.95,
        description="Quenched & tempered alloy steel, heavy-duty preloaded joints",
    ),
    "12.9": ISOPropertyClass(
        code="12.9",
        d_min_mm=5.0,
        d_max_mm=36.0,
        Sp_MPa=970.0,
        Sy_MPa=1100.0,
        Sut_MPa=1220.0,
        E_MPa=207000.0,
        Se_MPa=190.0,
        cost_index=2.50,
        description="Quenched & tempered alloy steel, ultra-high-strength compact joints",
    ),
}


def get_property_class(code: str) -> ISOPropertyClass:
    """Return ISOPropertyClass by code string (e.g. '5.8', '8.8')."""
    key = code.strip()
    if key not in ISO_PROPERTY_CLASSES:
        raise KeyError(f"Unsupported ISO property class '{code}'. Available: {list(ISO_PROPERTY_CLASSES)}")
    return ISO_PROPERTY_CLASSES[key]
