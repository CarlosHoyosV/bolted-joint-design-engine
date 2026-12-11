"""Public ISO fastener standards and engineering material catalogs."""

from .iso_geometry import (
    BoltGeometry,
    STANDARD_LENGTHS_MM,
    compute_thread_length_mm,
    estimate_assembly_mass_g,
    get_bolt_geometry,
    select_standard_length_mm,
)
from .iso_grades import ISO_PROPERTY_CLASSES, ISOPropertyClass, get_property_class
from .iso_threads import ISO_COARSE_THREADS, MetricThread, get_thread
from .materials import ENGINEERING_MATERIALS, EngineeringMaterial, get_material

__all__ = [
    "MetricThread",
    "ISO_COARSE_THREADS",
    "get_thread",
    "ISOPropertyClass",
    "ISO_PROPERTY_CLASSES",
    "get_property_class",
    "BoltGeometry",
    "STANDARD_LENGTHS_MM",
    "get_bolt_geometry",
    "select_standard_length_mm",
    "compute_thread_length_mm",
    "estimate_assembly_mass_g",
    "EngineeringMaterial",
    "ENGINEERING_MATERIALS",
    "get_material",
]
