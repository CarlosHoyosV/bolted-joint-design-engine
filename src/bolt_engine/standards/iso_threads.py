"""ISO 261 / ISO 262 metric screw thread dimensions (coarse pitch series, SI / NOM-008-SE-2021)."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class MetricThread:
    """Standard ISO 261/262 metric thread specification."""

    designation: str
    d_mm: float
    pitch_mm: float
    dr_mm: float
    At_mm2: float
    series: str = "coarse"

    @property
    def Ad_mm2(self) -> float:
        """Nominal unthreaded shank cross-sectional area (mm^2)."""
        return math.pi * (self.d_mm ** 2) / 4.0

    @property
    def dt_eq_mm(self) -> float:
        """Equivalent tensile-stress diameter sqrt(4 * At / pi) for FEA submodels (mm)."""
        return math.sqrt(4.0 * self.At_mm2 / math.pi)


# Standard ISO 261/262 coarse threads (M6 to M24)
ISO_COARSE_THREADS: dict[str, MetricThread] = {
    "M6": MetricThread("M6x1.0", 6.0, 1.0, 4.77, 20.1),
    "M8": MetricThread("M8x1.25", 8.0, 1.25, 6.47, 36.6),
    "M10": MetricThread("M10x1.5", 10.0, 1.5, 8.16, 58.0),
    "M12": MetricThread("M12x1.75", 12.0, 1.75, 9.85, 84.3),
    "M14": MetricThread("M14x2.0", 14.0, 2.0, 11.55, 115.0),
    "M16": MetricThread("M16x2.0", 16.0, 2.0, 13.55, 157.0),
    "M20": MetricThread("M20x2.5", 20.0, 2.5, 16.93, 245.0),
    "M24": MetricThread("M24x3.0", 24.0, 3.0, 20.32, 353.0),
}


def get_thread(size_key: str) -> MetricThread:
    """Return MetricThread by key such as 'M10' or 'M10x1.5'."""
    normalized = size_key.strip().upper().split("X")[0]
    if normalized not in ISO_COARSE_THREADS:
        raise KeyError(f"Unsupported ISO thread size '{size_key}'. Available: {list(ISO_COARSE_THREADS)}")
    return ISO_COARSE_THREADS[normalized]
