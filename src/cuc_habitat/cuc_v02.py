#!/usr/bin/env python3
"""CUC v0.2 field diagnostics and persistence bridge for CUC Habitat.

Maps HabitatState into canonical CUC v0.2 observables defined in CHARTER.md
(v0.2.0-draft.1, G01-T003): multiscale coherence (r_L, r_I, r_G), interface
mismatch (M_I), constraint fitness (chi_M), throughput adequacy (psi_J),
composite Darkness D(t), reduced propensity Q_CUC, and OCP return checks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .models import HabitatState, SignalKind


@dataclass(frozen=True, slots=True)
class FieldDiagnostics:
    """Snapshot of CUC v0.2 field observables for a HabitatState."""

    r_local: float
    r_interface: float
    r_global: float
    delta_lg: float
    interface_mismatch: float
    constraint_fitness: float
    throughput_adequacy: float
    darkness: float
    darkness_attenuation: float
    propensity_q_cuc: float
    org_distance: float
    is_viable: bool
    is_org_preserved: bool


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def evaluate_field_state(
    state: HabitatState,
    energy_star: float = 75.0,
    energy_width: float = 35.0,
    eps_org: float = 0.35,
) -> FieldDiagnostics:
    """Compute canonical CUC v0.2 observables from a HabitatState.

    Implements [CUC-7, CUC-9, CUC-11, CUC-13, CUC-18..21, CUC-31, DAR-2, DAR-4].
    """
    # 1. Local subsystem coherence r_L [CUC-18]: balance across Core, Storage, Work objects
    s_core = _clamp01(state.stability / 100.0)
    s_store = _clamp01(state.storage_order / 100.0)
    obj_scores = [obj.integrity / 100.0 for obj in state.objects.values()]
    s_work = _clamp01(sum(obj_scores) / len(obj_scores)) if obj_scores else 1.0

    r_local = _clamp01((s_core + s_store + s_work) / 3.0)

    # 2. Interface coherence r_I & mismatch M_I [CUC-20, CUC-21]: signal queue & salience traps
    false_urgent = sum(
        1 for sig in state.unresolved_signals if sig.kind == SignalKind.FALSE_URGENT
    )
    other_signals = len(state.unresolved_signals) - false_urgent
    raw_mismatch = (false_urgent * 0.30) + (other_signals * 0.10)
    interface_mismatch = _clamp01(raw_mismatch)
    r_interface = 1.0 - interface_mismatch

    # 3. Global coherence r_G [CUC-16] & multiscale divergence Delta_LG [CUC-19]
    r_global = _clamp01(0.65 * r_local + 0.35 * r_interface)
    delta_lg = r_local - r_global

    # 4. Constraint fitness chi_M [CUC-11]: structural channel & asset readiness
    chi_m = _clamp01(0.50 * s_store + 0.50 * s_work)

    # 5. Throughput adequacy psi_J [CUC-13]: Gaussian operating window on energy capacity
    z_energy = (float(state.energy) - energy_star) / energy_width
    psi_j = _clamp01(math.exp(-0.5 * z_energy * z_energy))

    # 6. Composite Darkness D(t) [DAR-2] & attenuation exp(-D(t)) [DAR-4]
    noise_level = _clamp01(len(state.unresolved_signals) / 6.0)
    boundary_failure = _clamp01(1.0 - s_core)
    darkness = max(
        0.0,
        0.25 * (1.0 - r_global)
        + 0.25 * noise_level
        + 0.25 * boundary_failure
        + 0.25 * interface_mismatch,
    )
    attenuation = math.exp(-darkness)

    # 7. Organization distance d_O [CUC-7], viability I_V [CUC-9], and Q_CUC [CUC-31]
    org_distance = (
        0.45 * (1.0 - s_core)
        + 0.30 * (1.0 - chi_m)
        + 0.25 * interface_mismatch
    )
    is_viable = state.energy >= 20 and state.stability >= 25
    is_org_preserved = org_distance <= eps_org

    lambda_bad = (false_urgent * 0.25) + max(0.0, (50.0 - state.energy) / 100.0)
    propensity_q_cuc = (
        r_global * chi_m * psi_j * (attenuation / (1.0 + lambda_bad))
    )

    return FieldDiagnostics(
        r_local=r_local,
        r_interface=r_interface,
        r_global=r_global,
        delta_lg=delta_lg,
        interface_mismatch=interface_mismatch,
        constraint_fitness=chi_m,
        throughput_adequacy=psi_j,
        darkness=darkness,
        darkness_attenuation=attenuation,
        propensity_q_cuc=propensity_q_cuc,
        org_distance=org_distance,
        is_viable=is_viable,
        is_org_preserved=is_org_preserved,
    )


def evaluate_ocp_return(
    diagnostics_history: list[FieldDiagnostics],
    eps_return: float = 0.25,
) -> dict[str, object]:
    """Evaluate Orbital Coherence Principle bounded return across an episode [OCP-1, OCP-2]."""
    if not diagnostics_history:
        return {
            "bounded": False,
            "returned": False,
            "survived": False,
            "ocp_passed": False,
            "min_q_cuc": 0.0,
            "max_darkness": 0.0,
        }

    bounded = all(d.org_distance <= 0.75 for d in diagnostics_history)
    survived = all(d.is_viable for d in diagnostics_history)

    exited = False
    returned = True
    for d in diagnostics_history:
        if not d.is_org_preserved:
            exited = True
            returned = False
        elif exited and d.org_distance <= eps_return and d.is_viable:
            returned = True

    ocp_passed = bounded and returned and survived
    return {
        "bounded": bounded,
        "returned": returned,
        "survived": survived,
        "ocp_passed": ocp_passed,
        "min_q_cuc": round(min(d.propensity_q_cuc for d in diagnostics_history), 4),
        "max_darkness": round(max(d.darkness for d in diagnostics_history), 4),
    }

