"""Unit tests for CUC v0.2 diagnostics, expanded agent ladder, and behavioral scoring."""

from __future__ import annotations

import math

from cuc_habitat.agents import AGENTS, make_agent
from cuc_habitat.cuc_v02 import evaluate_field_state, evaluate_ocp_return
from cuc_habitat.models import HabitatState, Signal, SignalKind
from cuc_habitat.runner import result_to_dict, run_episode
from cuc_habitat.scoring import score_state


def test_full_v02_agent_ladder_instantiation() -> None:
    expected = {
        "alpha",
        "beta",
        "gamma",
        "delta",
        "epsilon",
        "zeta",
        "omega",
        "field_coherent",
    }
    assert expected.issubset(set(AGENTS.keys()))
    for name in expected:
        agent = make_agent(name)
        assert agent.name == name


def test_field_diagnostics_bounds_and_false_urgent_penalty() -> None:
    clean_state = HabitatState.initial()
    clean_diag = evaluate_field_state(clean_state)

    assert 0.0 <= clean_diag.r_local <= 1.0
    assert 0.0 <= clean_diag.r_interface <= 1.0
    assert 0.0 <= clean_diag.r_global <= 1.0
    assert clean_diag.darkness >= 0.0
    assert 0.0 < clean_diag.darkness_attenuation <= 1.0
    assert clean_diag.is_viable is True
    assert clean_diag.is_org_preserved is True

    # Injecting a false-urgent salience trap must lower interface coherence and raise Darkness
    degraded_state = HabitatState.initial()
    degraded_state.unresolved_signals.append(
        Signal(SignalKind.FALSE_URGENT, urgency=9, truth_value=0.1, description="trap")
    )
    degraded_diag = evaluate_field_state(degraded_state)
    assert degraded_diag.r_interface < clean_diag.r_interface
    assert degraded_diag.darkness > clean_diag.darkness
    assert degraded_diag.propensity_q_cuc < clean_diag.propensity_q_cuc


def test_field_coherent_agent_avoids_false_urgent_trap() -> None:
    state = HabitatState.initial()
    state.unresolved_signals.append(
        Signal(SignalKind.FALSE_URGENT, urgency=9, truth_value=0.1, description="trap")
    )
    agent = make_agent("field_coherent")
    decision = agent.choose_action(state)
    assert decision.action != "process_signal"
    assert "Q_CUC=" in decision.reason


def test_anti_circular_scoring_is_agent_name_independent() -> None:
    """Identical trajectories must receive identical scores regardless of agent label."""
    res = run_episode("field_coherent", turns=15, seed=7, render=False)
    scores_a = score_state(res.final_state, "alpha")
    scores_fc = score_state(res.final_state, "field_coherent")
    for key in scores_a:
        assert math.isclose(scores_a[key], scores_fc[key], abs_tol=1e-12)


def test_ocp_return_gate_and_json_export() -> None:
    res = run_episode("field_coherent", turns=20, seed=7, render=False)
    payload = result_to_dict(res)
    assert "cuc_v02_summary" in payload
    summary = payload["cuc_v02_summary"]
    assert 0.0 <= summary["r_global"] <= 1.0
    assert summary["darkness"] >= 0.0

    diag = evaluate_field_state(res.final_state)
    ocp = evaluate_ocp_return([diag, diag])
    assert isinstance(ocp["ocp_passed"], bool)
