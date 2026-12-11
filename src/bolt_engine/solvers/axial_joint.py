"""Analytical axial-loaded bolted joint solver (SI / NOM-008-SE-2021).

Implements:
- Juvinall & Marshek (2013), Ch. 10 static overload & preload sizing methodology.
- Budynas & Nisbett / Shigley (2020), Ch. 8 bolt stiffness (Eq. 8-17),
  multi-layer Rotscher 30-degree frusta member stiffness (Eq. 8-20),
  joint stiffness constant C, and static safety factors (n_p, n_L, n_0).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..standards import (
    BoltGeometry,
    ISOPropertyClass,
    MetricThread,
    compute_thread_length_mm,
    estimate_assembly_mass_g,
    get_bolt_geometry,
    get_material,
    get_property_class,
    get_thread,
    select_standard_length_mm,
)

TAN_30 = math.tan(math.radians(30.0))  # ~0.577350269
ALPHA_DEG = 30.0


@dataclass(frozen=True)
class JointLayer:
    """A single clamped member or washer layer in the bolted stack."""

    name: str
    thickness_mm: float
    E_MPa: float
    material_key: str = "AISI_1020_STEEL"
    is_washer: bool = False


@dataclass(frozen=True)
class FrustumSegment:
    """One hollow frustum segment in the Rotscher 30-degree pressure-cone model."""

    index: int
    layer_name: str
    half: str  # "upper" or "lower"
    z_start_mm: float
    z_end_mm: float
    thickness_mm: float
    D_small_mm: float
    D_large_mm: float
    E_MPa: float
    stiffness_N_mm: float


@dataclass(frozen=True)
class AxialJointResult:
    """Complete analytical results for a single axial-loaded bolted joint."""

    thread: MetricThread
    prop_class: ISOPropertyClass
    geom: BoltGeometry
    layers: tuple[JointLayer, ...]
    frusta: tuple[FrustumSegment, ...]

    # Lengths (mm)
    grip_l_mm: float
    bolt_L_mm: float
    thread_LT_mm: float
    unthreaded_ld_mm: float
    threaded_lt_mm: float

    # Stiffnesses (N/mm == kN/m * 1e-3 -> 1e3 N/mm = 1 MN/m)
    kb_N_mm: float
    km_N_mm: float
    km_juvinall_N_mm: float
    stiffness_constant_C: float

    # Loads & Torque
    service_load_P_N: float
    design_factor_nd: float
    preload_ratio_Ki: float
    preload_Fi_N: float
    torque_K: float
    torque_T_Nm: float
    bolt_load_Fb_N: float
    member_load_Fm_N: float

    # Sizing & Safety Factors
    At_req_mm2: float
    n_static_area: float
    n_p: float
    n_L: float
    n_0: float
    bolt_stress_service_MPa: float
    bolt_stress_overload_MPa: float
    assembly_mass_g: float


def _frustum_stiffness_N_mm(t_mm: float, D_small_mm: float, d_mm: float, E_MPa: float) -> float:
    """Shigley Eq. (8-20) single frustum axial stiffness (N/mm) for alpha = 30 deg."""
    if t_mm <= 0.0:
        return float("inf")
    num = (1.155 * t_mm + D_small_mm - d_mm) * (D_small_mm + d_mm)
    den = (1.155 * t_mm + D_small_mm + d_mm) * (D_small_mm - d_mm)
    return (0.5774 * math.pi * E_MPa * d_mm) / math.log(num / den)


def _build_frusta(stack: list[JointLayer], d_mm: float, dw_mm: float) -> tuple[FrustumSegment, ...]:
    """Split clamped stack at midplane l/2 and build symmetric Rotscher 30-deg frusta."""
    total_l = sum(layer.thickness_mm for layer in stack)
    z_mid = total_l / 2.0
    frusta: list[FrustumSegment] = []

    z_cursor = 0.0
    idx = 1
    for layer in stack:
        z0 = z_cursor
        z1 = z_cursor + layer.thickness_mm
        z_cursor = z1

        # Split layer if it crosses the midplane z_mid
        sub_ranges: list[tuple[float, float, str]] = []
        if z1 <= z_mid + 1e-12:
            sub_ranges.append((z0, z1, "upper"))
        elif z0 >= z_mid - 1e-12:
            sub_ranges.append((z0, z1, "lower"))
        else:
            sub_ranges.append((z0, z_mid, "upper"))
            sub_ranges.append((z_mid, z1, "lower"))

        for sa, sb, half in sub_ranges:
            t_seg = sb - sa
            if t_seg <= 1e-9:
                continue
            if half == "upper":
                d_small = dw_mm + 2.0 * sa * TAN_30
                d_large = dw_mm + 2.0 * sb * TAN_30
            else:
                u_small = total_l - sb
                u_large = total_l - sa
                d_small = dw_mm + 2.0 * u_small * TAN_30
                d_large = dw_mm + 2.0 * u_large * TAN_30

            k_seg = _frustum_stiffness_N_mm(t_seg, d_small, d_mm, layer.E_MPa)
            frusta.append(
                FrustumSegment(
                    index=idx,
                    layer_name=layer.name,
                    half=half,
                    z_start_mm=round(sa, 4),
                    z_end_mm=round(sb, 4),
                    thickness_mm=round(t_seg, 4),
                    D_small_mm=round(d_small, 4),
                    D_large_mm=round(d_large, 4),
                    E_MPa=layer.E_MPa,
                    stiffness_N_mm=k_seg,
                )
            )
            idx += 1

    return tuple(frusta)


def solve_axial_joint(
    size_key: str,
    grade_code: str,
    plate_layers: list[JointLayer],
    service_load_P_N: float,
    design_factor_nd: float = 4.0,
    preload_ratio_Ki: float = 0.90,
    torque_K: float = 0.20,
    top_washer: bool = True,
    bottom_washer: bool = True,
    washer_material_key: str = "AISI_1020_STEEL",
    bolt_length_mm: float | None = None,
) -> AxialJointResult:
    """Solve an axial-loaded through-bolt joint in SI / NOM-008-SE-2021 units."""
    thread = get_thread(size_key)
    prop_class = get_property_class(grade_code)
    geom = get_bolt_geometry(size_key)
    washer_mat = get_material(washer_material_key)

    stack: list[JointLayer] = []
    if top_washer:
        stack.append(
            JointLayer(
                name="Top Washer (ISO 7089)",
                thickness_mm=geom.t_w_mm,
                E_MPa=washer_mat.E_MPa,
                material_key=washer_material_key,
                is_washer=True,
            )
        )
    stack.extend(plate_layers)
    if bottom_washer:
        stack.append(
            JointLayer(
                name="Bottom Washer (ISO 7089)",
                thickness_mm=geom.t_w_mm,
                E_MPa=washer_mat.E_MPa,
                material_key=washer_material_key,
                is_washer=True,
            )
        )

    grip_l_mm = sum(layer.thickness_mm for layer in stack)
    if bolt_length_mm is None:
        min_L = grip_l_mm + geom.H_mm + 2.0 * thread.pitch_mm
        bolt_L_mm = select_standard_length_mm(min_L)
    else:
        bolt_L_mm = float(bolt_length_mm)

    thread_LT_mm = compute_thread_length_mm(thread.d_mm, bolt_L_mm)
    unthreaded_ld_mm = max(bolt_L_mm - thread_LT_mm, 0.0)
    if unthreaded_ld_mm > grip_l_mm:
        unthreaded_ld_mm = grip_l_mm
    threaded_lt_mm = max(grip_l_mm - unthreaded_ld_mm, 0.0)

    # Bolt stiffness (Shigley Eq. 8-17): N/mm
    kb_N_mm = (thread.Ad_mm2 * thread.At_mm2 * prop_class.E_MPa) / (
        thread.Ad_mm2 * threaded_lt_mm + thread.At_mm2 * unthreaded_ld_mm
    )

    # Member stiffness (Shigley Eq. 8-20 multi-layer frusta): N/mm
    frusta = _build_frusta(stack, thread.d_mm, geom.dw_mm)
    inv_km = sum(1.0 / f.stiffness_N_mm for f in frusta)
    km_N_mm = 1.0 / inv_km

    # Juvinall Fig. 10.28 effective area stiffness for comparison
    Ac_juv = (math.pi / 16.0) * (
        5.0 * (thread.d_mm ** 2)
        + 6.0 * thread.d_mm * grip_l_mm * TAN_30
        + (grip_l_mm ** 2) * (TAN_30 ** 2)
    )
    E_eq_MPa = grip_l_mm / sum(layer.thickness_mm / layer.E_MPa for layer in stack)
    km_juvinall_N_mm = Ac_juv * E_eq_MPa / grip_l_mm

    C = kb_N_mm / (kb_N_mm + km_N_mm)

    preload_Fi_N = preload_ratio_Ki * thread.At_mm2 * prop_class.Sp_MPa
    torque_T_Nm = torque_K * preload_Fi_N * (thread.d_mm / 1000.0)

    bolt_load_Fb_N = preload_Fi_N + C * service_load_P_N
    member_load_Fm_N = preload_Fi_N - (1.0 - C) * service_load_P_N

    At_req_mm2 = (design_factor_nd * service_load_P_N) / prop_class.Sp_MPa
    n_static_area = (prop_class.Sp_MPa * thread.At_mm2) / service_load_P_N
    n_p = (prop_class.Sp_MPa * thread.At_mm2) / (C * service_load_P_N + preload_Fi_N)
    n_L = (prop_class.Sp_MPa * thread.At_mm2 - preload_Fi_N) / (C * service_load_P_N)
    n_0 = preload_Fi_N / ((1.0 - C) * service_load_P_N)

    bolt_stress_service_MPa = bolt_load_Fb_N / thread.At_mm2
    bolt_stress_overload_MPa = (design_factor_nd * service_load_P_N) / thread.At_mm2

    washer_count = int(top_washer) + int(bottom_washer)
    mass_g = estimate_assembly_mass_g(geom, bolt_L_mm, washer_count=washer_count)

    return AxialJointResult(
        thread=thread,
        prop_class=prop_class,
        geom=geom,
        layers=tuple(stack),
        frusta=frusta,
        grip_l_mm=round(grip_l_mm, 4),
        bolt_L_mm=bolt_L_mm,
        thread_LT_mm=thread_LT_mm,
        unthreaded_ld_mm=round(unthreaded_ld_mm, 4),
        threaded_lt_mm=round(threaded_lt_mm, 4),
        kb_N_mm=kb_N_mm,
        km_N_mm=km_N_mm,
        km_juvinall_N_mm=km_juvinall_N_mm,
        stiffness_constant_C=C,
        service_load_P_N=service_load_P_N,
        design_factor_nd=design_factor_nd,
        preload_ratio_Ki=preload_ratio_Ki,
        preload_Fi_N=preload_Fi_N,
        torque_K=torque_K,
        torque_T_Nm=torque_T_Nm,
        bolt_load_Fb_N=bolt_load_Fb_N,
        member_load_Fm_N=member_load_Fm_N,
        At_req_mm2=At_req_mm2,
        n_static_area=n_static_area,
        n_p=n_p,
        n_L=n_L,
        n_0=n_0,
        bolt_stress_service_MPa=bolt_stress_service_MPa,
        bolt_stress_overload_MPa=bolt_stress_overload_MPa,
        assembly_mass_g=mass_g,
    )
