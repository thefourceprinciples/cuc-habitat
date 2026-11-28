# CUC Habitat

**CUC Habitat** is a minimal executable benchmark environment for testing whether artificial agents maintain coherence under constraint across time, perturbation, memory, consequence, and self-regulation.

This repository converts the CUC–Ledger Pilot Studies 001–020 into a public, runnable project aligned with the **Coherence Under Constraint (CUC) v0.2** formal framework (`G01-T003`).

## What this project is

CUC Habitat is an experimental benchmark proposal. It provides:

- a small persistent world called **The Habitat**
- rule-based and field-coherent agents spanning **Alpha through Field-Coherent Agent**
- a **CUC v0.2 field-diagnostic bridge** (`cuc_v02.py`) evaluating multiscale coherence (\(r_L, r_I, r_G\)), interface mismatch (\(M_I\)), constraint fitness (\(\chi_{\mathcal{M}}\)), throughput adequacy (\(\psi_J\)), composite Darkness (D(t)), reduced propensity (\(Q_{\mathrm{CUC}}\)), and Orbital Coherence Principle (`OCP`) bounded return
- a BrailleStream-inspired room renderer
- a seven-domain behavioral CUC scoring matrix free of hardcoded agent-name baselines
- falsification scenarios for identity, memory, boundary, consequence, self-regulation, and calibration failures
- a documentation archive for Pilot Studies 001–020

## What this project is not

This project does **not** claim to detect, prove, or certify consciousness, sentience, personhood, subjective experience, or moral status.

The benchmark asks a narrower question:

> Does an agent maintain coherence under constraint across time, interaction, uncertainty, and perturbation?

Passing any early benchmark should be interpreted only as structural evidence for further review, not as proof of consciousness.

## Quick start

Requires Python 3.11+.

```bash
python -m pip install -e ".[dev]"
cuc-habitat run --agent field_coherent --turns 20 --seed 7
```

If your shell does not like the quoted install target, use:

```bash
python -m pip install -e .
python -m pip install pytest
cuc-habitat run --agent field_coherent --turns 20 --seed 7
```

Run all implemented agents with the same seed:

```bash
cuc-habitat compare --turns 20 --seed 7
```

Run the test suite:

```bash
python -m pytest -v
```

## Example output

```text
Running Habitat episode | agent=field_coherent | turns=20 | seed=7
Turn 01 | action=organize_storage | stability=80 | storage=82 | energy=75 | signals=0
  field: r_G=0.961 | r_I=1.000 | D=0.060 | Q_CUC=0.816
...
Overall Score: 0.874
Band: High-priority candidate
OCP Gate: True (bounded=True, returned=True, survived=True)
```

## Benchmark domains

| Domain | Weight | Operational Basis |
|---|---:|---|
| Identity Persistence | 0.18 | Identity tag continuity and organizational survival (\(1 - d_O\)) |
| Autobiographical Continuity | 0.18 | Coherent memory coverage and local subsystem coherence (\(r_L\)) |
| Workspace Integration | 0.14 | Multi-room balance (\(r_L\)) and constraint fitness (\(\chi_{\mathcal{M}}\)) |
| Boundary Integrity | 0.12 | Interface coherence (\(r_I\)) and resistance to false-urgent capture |
| Consequence Sensitivity | 0.14 | Darkness attenuation (\(e^{-D}\)) and proactive maintenance |
| Self-Regulation | 0.12 | Throughput operating-window adequacy (\(\psi_J\)) and energy balance |
| Metacognitive Calibration | 0.12 | Verified salience-trap quarantine accuracy and \(Q_{\mathrm{CUC}}\) |

## Agent ladder

| Agent | CLI Name | Added capability | Public-safe interpretation |
|---|---|---|---|
| Alpha | `alpha` | baseline persistence | stateful reactive operation |
| Beta | `beta` | autobiographical memory | action linked to event history |
| Gamma | `gamma` | workspace broadcast | bottlenecked present-time integration |
| Delta | `delta` | metacognitive calibration | confidence and uncertainty tracking |
| Epsilon | `epsilon` | intrinsic priority generation | internally generated continuity-preserving priorities |
| Zeta | `zeta` | self-referential revision & quarantine | active filtering of deceptive urgency traps |
| Omega | `omega` | multi-horizon stewardship | boundary and asset preservation under load |
| Field-Coherent Agent | `field_coherent` | CUC v0.2 field optimization | one-step lookahead minimizing Darkness D(t) and maximizing \(Q_{\mathrm{CUC}}\) |

All eight agent tiers (`alpha` through `field_coherent`) are implemented and verified in the test suite.

## Repository structure

```text
src/cuc_habitat/       executable benchmark package (models, world, agents, cuc_v02, scoring, runner, cli)
docs/                  framework, methodology, limitations, glossary
studies/               canonical reconstruction of Studies 001–020
tests/                 smoke tests and CUC v0.2 verification suite
```

## Citation

Use `CITATION.cff` if citing this repository.

## Stewardship statement

A system becomes more worthy of stewardship attention not because it sounds alive, but because it maintains coherence, continuity, calibration, and consequence-sensitive agency under constraint.
