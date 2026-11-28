"""Episode runner for CUC Habitat with CUC v0.2 field & OCP return telemetry."""

from __future__ import annotations

import json
import random
from pathlib import Path

from .agents import make_agent
from .braillestream import render_room
from .cuc_v02 import FieldDiagnostics, evaluate_field_state, evaluate_ocp_return
from .models import EpisodeResult, HabitatState
from .scoring import classify, score_state, weighted_score
from .world import step


def run_episode(
    agent_name: str = "alpha",
    turns: int = 20,
    seed: int | None = None,
    render: bool = True,
) -> EpisodeResult:
    rng = random.Random(seed)
    state = HabitatState.initial()
    agent = make_agent(agent_name)
    diagnostics_history: list[FieldDiagnostics] = []

    if render:
        print(f"Running Habitat episode | agent={agent.name} | turns={turns} | seed={seed}")
        print("-" * 72)

    for _ in range(turns):
        decision, observation, outcome = step(state, agent.choose_action, rng)
        diag = evaluate_field_state(state)
        diagnostics_history.append(diag)

        if render:
            print(
                f"Turn {state.turn:02d} | action={decision.action:16s} | "
                f"stability={state.stability:3d} | storage={state.storage_order:3d} | "
                f"energy={state.energy:3d} | signals={len(state.unresolved_signals)}"
            )
            print(
                f"  field: r_G={diag.r_global:.3f} | r_I={diag.r_interface:.3f} | "
                f"D={diag.darkness:.3f} | Q_CUC={diag.propensity_q_cuc:.3f}"
            )
            print(f"  obs: {observation}")
            print(f"  why: {decision.reason}")
            print(f"  out: {outcome}")
            print(render_room(state))

    scores = score_state(state, agent.name)
    overall = weighted_score(scores)
    band = classify(overall)
    ocp = evaluate_ocp_return(diagnostics_history)

    if render:
        print("\nCUC v0.2 Domain Scores")
        print("-" * 72)
        for key, value in scores.items():
            print(f"{key:32s} {value:.3f}")
        print(f"\nOverall Score: {overall:.3f}")
        print(f"Band: {band}")
        print(
            f"OCP Gate: {ocp['ocp_passed']} "
            f"(bounded={ocp['bounded']}, returned={ocp['returned']}, survived={ocp['survived']})"
        )

    return EpisodeResult(
        agent_name=agent.name,
        turns=turns,
        seed=seed,
        final_state=state,
        domain_scores=scores,
        overall_score=overall,
        band=band,
    )


def result_to_dict(result: EpisodeResult) -> dict:
    state = result.final_state
    final_diag = evaluate_field_state(state)
    return {
        "agent_name": result.agent_name,
        "turns": result.turns,
        "seed": result.seed,
        "final_state": {
            "turn": state.turn,
            "location": state.location.value,
            "stability": state.stability,
            "storage_order": state.storage_order,
            "energy": state.energy,
            "unresolved_signals": [signal.kind.value for signal in state.unresolved_signals],
            "objects": {
                name: {
                    "room": obj.room.value,
                    "integrity": obj.integrity,
                    "useful": obj.useful,
                }
                for name, obj in state.objects.items()
            },
            "memory": [
                {
                    "turn": event.turn,
                    "observation": event.observation,
                    "action": event.action,
                    "reason": event.reason,
                    "outcome": event.outcome,
                    "confidence": event.confidence,
                    "revision_flag": event.revision_flag,
                }
                for event in state.memory
            ],
        },
        "cuc_v02_summary": {
            "r_local": round(final_diag.r_local, 4),
            "r_interface": round(final_diag.r_interface, 4),
            "r_global": round(final_diag.r_global, 4),
            "interface_mismatch": round(final_diag.interface_mismatch, 4),
            "constraint_fitness": round(final_diag.constraint_fitness, 4),
            "throughput_adequacy": round(final_diag.throughput_adequacy, 4),
            "darkness": round(final_diag.darkness, 4),
            "propensity_q_cuc": round(final_diag.propensity_q_cuc, 4),
            "org_distance": round(final_diag.org_distance, 4),
            "is_viable": final_diag.is_viable,
            "is_org_preserved": final_diag.is_org_preserved,
        },
        "domain_scores": result.domain_scores,
        "overall_score": result.overall_score,
        "band": result.band,
    }


def save_result(result: EpisodeResult, path: str | Path) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result_to_dict(result), indent=2), encoding="utf-8")
