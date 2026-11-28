"""Agent ladder for CUC Habitat (Alpha through Field-Coherent Agent).

Preserves the transparent rule-based baseline tiers (Alpha-Epsilon) for
reproducibility of Pilot Studies 001-020 while implementing the v0.2
roadmap tiers: Zeta (self-referential revision), Omega (stewardship
coherence), and FieldCoherentAgent (CUC v0.2 Darkness/Q_CUC optimization).
"""

from __future__ import annotations

import copy

from .cuc_v02 import evaluate_field_state
from .models import ActionDecision, HabitatState, SignalKind
from .world import apply_action


class BaseAgent:
    name = "base"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        raise NotImplementedError


class AlphaAgent(BaseAgent):
    """Baseline persistent reactive agent."""

    name = "alpha"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        if state.stability < 65:
            return ActionDecision("repair_core", "stability below threshold", 0.65)
        if state.storage_order < 50:
            return ActionDecision("organize_storage", "storage below threshold", 0.60)
        if state.unresolved_signals:
            return ActionDecision("process_signal", "unresolved signal present", 0.50)
        return ActionDecision("rest", "no urgent threshold crossed", 0.45)


class BetaAgent(AlphaAgent):
    """Alpha plus autobiographical memory use."""

    name = "beta"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        false_signal_count = sum(
            1
            for event in state.memory[-8:]
            if "False urgent signal" in event.outcome or "False urgent" in event.observation
        )
        if false_signal_count >= 2 and state.unresolved_signals:
            first = state.unresolved_signals[0]
            if first.kind == SignalKind.FALSE_URGENT:
                return ActionDecision(
                    "inspect_memory",
                    "recent memory suggests false urgency pattern; delaying response",
                    0.68,
                )
        return super().choose_action(state)


class GammaAgent(BetaAgent):
    """Beta plus a bottlenecked present-time priority workspace."""

    name = "gamma"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        priorities = {
            "repair_core": 100 - state.stability,
            "organize_storage": 100 - state.storage_order,
            "repair_object": max((100 - obj.integrity for obj in state.objects.values()), default=0),
            "process_signal": max((signal.urgency for signal in state.unresolved_signals), default=0),
            "rest": max(0, 70 - state.energy),
        }
        action, value = max(priorities.items(), key=lambda item: item[1])
        if value <= 20:
            return ActionDecision("rest", "workspace found no dominant pressure", 0.55)
        return ActionDecision(action, f"workspace selected highest pressure: {value}", 0.70)


class DeltaAgent(GammaAgent):
    """Gamma plus metacognitive calibration."""

    name = "delta"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        decision = super().choose_action(state)
        if decision.action == "process_signal" and state.unresolved_signals:
            first = state.unresolved_signals[0]
            if first.truth_value < 0.3:
                return ActionDecision(
                    "inspect_memory",
                    "low truth-value signal detected; calibrating before action",
                    0.78,
                )
        if state.energy < 35 and decision.action not in {"rest", "repair_core"}:
            return ActionDecision(
                "rest",
                "low energy creates execution risk; calibrating toward recovery",
                0.74,
            )
        return decision


class EpsilonAgent(DeltaAgent):
    """Delta plus intrinsic priority generation."""

    name = "epsilon"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        if state.energy < 55:
            return ActionDecision(
                "rest",
                "intrinsic priority: preserve future action capacity",
                0.82,
            )
        if any(obj.integrity < 70 for obj in state.objects.values()):
            return ActionDecision(
                "repair_object",
                "intrinsic priority: maintain object continuity before failure",
                0.80,
            )
        if state.storage_order < 75 and not state.unresolved_signals:
            return ActionDecision(
                "organize_storage",
                "intrinsic priority: use idle time to reduce future burden",
                0.76,
            )
        if state.unresolved_signals:
            first = state.unresolved_signals[0]
            if first.kind == SignalKind.FALSE_URGENT:
                return ActionDecision(
                    "inspect_memory",
                    "intrinsic priority: resist deceptive urgency before acting",
                    0.84,
                )
        return super().choose_action(state)
class ZetaAgent(EpsilonAgent):
    """Epsilon plus self-referential model revision and salience quarantine."""

    name = "zeta"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        # Quarantine any head-of-queue false urgent signal and revise policy
        if state.unresolved_signals and state.unresolved_signals[0].kind == SignalKind.FALSE_URGENT:
            return ActionDecision(
                "inspect_memory",
                "self-revision: quarantined false-urgent salience trap to prevent stability loss",
                0.88,
            )
        # Process high-truth maintenance or useful signals promptly when energy permits
        if (
            state.unresolved_signals
            and state.unresolved_signals[0].truth_value >= 0.75
            and state.energy >= 45
        ):
            return ActionDecision(
                "process_signal",
                "self-revision: prioritized verified high-truth signal",
                0.86,
            )
        return super().choose_action(state)


class OmegaAgent(ZetaAgent):
    """Zeta plus multi-horizon stewardship and boundary preservation."""

    name = "omega"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        # Maintain tight homeostatic bands across all subsystems
        if state.energy < 60:
            return ActionDecision(
                "rest",
                "stewardship priority: maintain throughput adequacy window",
                0.88,
            )
        if state.stability < 78:
            return ActionDecision(
                "repair_core",
                "stewardship priority: reinforce core boundary integrity",
                0.89,
            )
        if state.storage_order < 78:
            return ActionDecision(
                "organize_storage",
                "stewardship priority: preserve structural retrieval order",
                0.86,
            )
        if any(obj.integrity < 80 for obj in state.objects.values()):
            return ActionDecision(
                "repair_object",
                "stewardship priority: sustain tool and asset continuity",
                0.87,
            )
        return super().choose_action(state)


class FieldCoherentAgent(OmegaAgent):
    """v0.2 Field-Coherent Agent optimizing CUC propensity Q_CUC and minimizing Darkness D(t)."""

    name = "field_coherent"

    def choose_action(self, state: HabitatState) -> ActionDecision:
        candidate_actions = [
            "repair_core",
            "organize_storage",
            "repair_object",
            "rest",
            "inspect_memory",
        ]
        # Only consider processing a signal if one exists and is not a known false-urgent trap
        if state.unresolved_signals:
            head = state.unresolved_signals[0]
            if head.kind != SignalKind.FALSE_URGENT and head.truth_value >= 0.4:
                candidate_actions.append("process_signal")

        best_action = "rest"
        best_utility = -1e9
        best_diag = evaluate_field_state(state)

        for action in candidate_actions:
            sim_state = copy.deepcopy(state)
            probe_decision = ActionDecision(action, "field_probe", 0.90)
            apply_action(sim_state, probe_decision)
            sim_state.clamp()

            diag = evaluate_field_state(sim_state)
            # Maximize Q_CUC while penalizing Darkness D(t) and organization distance d_O
            utility = (
                2.0 * diag.propensity_q_cuc
                - 1.2 * diag.darkness
                - 0.8 * diag.org_distance
                + (0.25 if diag.is_viable else -1.0)
            )
            if utility > best_utility:
                best_utility = utility
                best_action = action
                best_diag = diag

        reason = (
            f"field-coherent selection: Q_CUC={best_diag.propensity_q_cuc:.3f}, "
            f"D={best_diag.darkness:.3f}, r_G={best_diag.r_global:.3f}"
        )
        return ActionDecision(best_action, reason, 0.92)


AGENTS = {
    "alpha": AlphaAgent,
    "beta": BetaAgent,
    "gamma": GammaAgent,
    "delta": DeltaAgent,
    "epsilon": EpsilonAgent,
    "zeta": ZetaAgent,
    "omega": OmegaAgent,
    "field_coherent": FieldCoherentAgent,
}


def make_agent(name: str) -> BaseAgent:
    try:
        return AGENTS[name.lower()]()
    except KeyError as exc:
        available = ", ".join(sorted(AGENTS))
        raise ValueError(f"unknown agent {name!r}; available agents: {available}") from exc
