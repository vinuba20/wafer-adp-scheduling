# Wafer-lot scheduling with Approximate Dynamic Programming

A research-oriented Python implementation of the wafer-lot scheduling problem and the ADP framework described in Chapter 4 of Sungwon Hong, *Optimization Models for Capacity Estimation and Scheduling Problems in Semiconductor Wafer Fabrication Lines* (Seoul National University, 2025).

## Included

- State representation based on the paper: chamber availability, cassette-module availability and occupancy, scheduled bundles, remaining targets, and last bundle per chamber.
- Feasible chamber/bundle actions, state transitions, and fulfilled-target contribution.
- Rollout heuristic with multiple bundle-ordering rules.
- Two upper-bound options: **relaxed Linear Programming (LP)** and **Network Flow (NF)**.
- ADP value interpolation `eta*UB + (1-eta)*LB`, pruning, and relative-gap stopping.
- **Added improvement (not part of the paper's original value-only beam selection): bundle-set-diverse beam selection.** At each stage it first retains the highest-value state for each distinct set of scheduled bundles, then fills remaining beam slots by the standard ADP value ranking. This reduces beam crowding by states that have scheduled the same bundle subset. The paper-style `--selection paper` mode remains available for comparison.
- Command-line runner, Streamlit demonstration app, sample synthetic instance, and tests.

The Virtual Equipment (VE) upper-bound option has intentionally been removed from this version. The project offers LP and NF only.

## Setup

Python 3.10 or later is required.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -e ".[dashboard,test]"
```

## Run the command-line solver

```bash
wafer-adp --instance data/sample_instance.json --method lp
wafer-adp --instance data/sample_instance.json --method nf
# 24-chamber synthetic benchmark
wafer-adp --instance data/instance_24_chambers.json --method nf --selection diverse
```

Or without installing the command entry point:

```bash
PYTHONPATH=src python main.py --instance data/sample_instance.json --method lp
```

## Launch the live demonstration interface

```bash
streamlit run app.py
```

Choose LP or NF, set `kappa`, `eta`, and `delta`, and run ADP. The dashboard displays the feasible objective (LB), reported upper bound, relative gap, schedule, and ADP stage trace. The state-selection dropdown compares the paper-style beam with the added diversity-preserving strategy.

## Added benchmark instance

`data/instance_24_chambers.json` is a synthetic scale-up instance with 24 chambers (4 equipment groups × 6 chambers), 16 lots, and 36 wafer bundles. It is intended for experiments and demonstration; it is not industrial data from the dissertation. For runtime control, start with a smaller `--max-states` and NF bound, then increase the search budget.

## Paper parameters

The dissertation's reported parameter experiments select `kappa=50` and `eta=0.2`; `beta=6` is the maximum wafer-bundle size used when creating bundles. `delta` is the relative-gap stopping threshold supplied to Algorithm 4.4. These are configurable in the software.

## Important reproduction note

This is a **paper-based implementation**, not a claim of bit-for-bit reproduction of the dissertation's industrial experiments. The dissertation's private industrial dataset and original solver environment are not supplied. The included JSON instance is synthetic and intended for demonstrating the software. The LP/NF formulations are software reconstructions from the dissertation description and should be validated against the printed equations and benchmark data before reporting research results.

## Project structure

- `src/wafer_adp/models.py` — problem data structures and ADP configuration
- `src/wafer_adp/environment.py` — state, feasible actions, and transitions
- `src/wafer_adp/heuristics.py` — rollout heuristic
- `src/wafer_adp/bounds.py` — LP and NF upper bounds
- `src/wafer_adp/adp.py` — ADP search procedure
- `src/wafer_adp/bundling.py` — bundle splitting utility
- `app.py` — Streamlit live demonstration interface
- `data/sample_instance.json` — synthetic example
- `tests/` — automated tests

## Reference

Hong, Sungwon (2025). *Optimization Models for Capacity Estimation and Scheduling Problems in Semiconductor Wafer Fabrication Lines*. Ph.D. dissertation, Department of Industrial Engineering, Seoul National University. Chapter 4, especially Sections 4.3–4.6 and Appendix C.

## Compare both upper-bound models

Run both ADP variants on the same instance (default):

```bash
wafer-adp --instance data/instance_24_chambers.json --method both
```

The JSON report contains a side-by-side `comparison` list for the LP relaxation
and network-flow (NF) upper-bound models, including feasible objective/lower
bound, upper bound, relative gap, runtime, explored/pruned states, and each
model's schedule. Schedule rows report `start_time`, `process_start` (after
setup), and `finish_time` in the instance's time units.

Run the interactive comparison dashboard:

```bash
streamlit run app.py
```

The dashboard runs both models and displays performance metrics plus timestamped
lot/bundle schedules. You can still run one model from the CLI with
`--method lp` or `--method nf`.
