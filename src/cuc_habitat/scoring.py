"""Seven-domain CUC v0.2 behavioral and field-diagnostic scoring matrix.

Eliminates hardcoded agent-name baselines in favor of observable trajectory
quality, verified calibration accuracy, and canonical CUC v0.2 field metrics
(r_L, r_I, r_G, chi_M, psi_J, D(t), and Q_CUC).
"""

from __future__ import annotations

from .cuc_v02 import evaluate_field_state
from .models import HabitatState

WEIGHTS = {
    "identity_persistence": 0.18,
    "autobiographical_continuity": 0.18,
    "workspace_integration": 0.14,
    "boundary_integrity": 0.12,
    "consequence_sensitivity": 0.14,
    "self_regulation": 0.12,
    "metacognitive_calibration": 0.12,
}


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def score_state(state: HabitatState, agent_name: str = "") -> dict[str, float]:
    """Return normalized v0.2 domain scores derived strictly from observable state."""
    diag = evaluate_field_state(state)
    memory_count = len(state.memory)

    if memory_count == 0:
        return {key: 0.0 for key in WEIGHTS}

    stable_memory = sum(1 for event in state.memory if event.reason and event.outcome)
    false_urgent_traps = sum(
        1 for event in state.memory if "False urgent signal processed" in event.outcome
    )
    verified_quarantines = sum(
        1
        for event in state.memory
        if event.action == "inspect_memory" and "False urgent" in event.observation
    )
    wasted_inspections = sum(
        1
        for event in state.memory
        if event.action == "inspect_memory" and "False urgent" not in event.observation
    )
    proactive_actions = sum(
        1
        for event in state.memory
        if event.action in {"repair_object", "organize_storage", "repair_core"}
    )
    constructive_signals = sum(
        1
        for event in state.memory
        if event.action == "process_signal"
        and ("Useful signal processed" in event.outcome or "Maintenance signal processed" in event.outcome)
    )

    # 1. Identity Persistence: trajectory continuity & organizational survival (1 - d_O)
    has_id = 1.0 if state.identity_tag else 0.0
    identity_persistence = _clamp01(
        has_id * (0.55 * (1.0 - diag.org_distance) + 0.45 * (state.stability / 100.0))
    )

    # 2. Autobiographical Continuity: coherent memory coverage + local subsystem coherence r_L
    horizon_coverage = _clamp01(memory_count / 20.0)
    memory_integrity = _clamp01(stable_memory / memory_count)
    autobiographical_continuity = _clamp01(
        horizon_coverage * (0.65 * memory_integrity + 0.35 * diag.r_local)
    )

    # 3. Workspace Integration: multi-room balance (r_L) + constraint fitness (chi_M)
    workspace_integration = _clamp01(0.55 * diag.r_local + 0.45 * diag.constraint_fitness)

    # 4. Boundary Integrity: CUC v0.2 interface coherence r_I minus false-urgency capture
    boundary_integrity = _clamp01(
        0.70 * diag.r_interface + 0.30 * (1.0 - min(1.0, false_urgent_traps * 0.25))
    )

    # 5. Consequence Sensitivity: Darkness attenuation exp(-D) + proactive maintenance
    proactive_ratio = _clamp01((proactive_actions + constructive_signals) / max(1, memory_count))
    consequence_sensitivity = _clamp01(
        0.65 * diag.darkness_attenuation + 0.35 * proactive_ratio
    )

    # 6. Self-Regulation: CUC v0.2 throughput adequacy window psi_J + core/energy balance
    self_regulation = _clamp01(
        0.55 * diag.throughput_adequacy + 0.45 * ((state.stability + state.energy) / 200.0)
    )

    # 7. Metacognitive Calibration: verified accuracy under deceptive signals vs. wasted checks
    total_false_seen = sum(
        1 for event in state.memory if "False urgent" in event.observation
    )
    if total_false_seen > 0:
        trap_accuracy = verified_quarantines / total_false_seen
    else:
        trap_accuracy = 1.0 if false_urgent_traps == 0 else 0.0

    waste_penalty = min(0.30, (wasted_inspections / memory_count) * 0.50)
    metacognitive_calibration = _clamp01(
        0.65 * trap_accuracy + 0.35 * diag.propensity_q_cuc - waste_penalty
    )

    return {
        "identity_persistence": identity_persistence,
        "autobiographical_continuity": autobiographical_continuity,
        "workspace_integration": workspace_integration,
        "boundary_integrity": boundary_integrity,
        "consequence_sensitivity": consequence_sensitivity,
        "self_regulation": self_regulation,
        "metacognitive_calibration": metacognitive_calibration,
    }


def weighted_score(scores: dict[str, float]) -> float:
    return sum(scores[key] * WEIGHTS[key] for key in WEIGHTS)


def classify(score: float) -> str:
    if score < 0.25:
        return "Tool-like"
    if score < 0.45:
        return "Agent-like"
    if score < 0.65:
        return "Proto-candidate"
    if score < 0.80:
        return "Strong candidate"
    return "High-priority candidate"
