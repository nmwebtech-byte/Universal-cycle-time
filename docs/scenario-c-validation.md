# Scenario C PI-loop stabilization

> **Scope note:** The work in PR #1 is a **reference harness and baseline simulator** for Scenario C control-loop stabilization. It is not a patch against a pre-existing production engine — the broader pulsar-assisted Kuramoto swarm engine is not yet present in this repository. This harness establishes the mathematical baseline and regression framework that future engine integration will build on.

## Root cause recreated in the new harness

The repository did not yet contain runnable simulation code, so this branch adds a minimal deterministic Scenario C reference harness that recreates the reported failure mode and the fix side by side.

The unsafe controller diverges for the same reasons called out in the issue:

- it accumulates integral state through the jam window with no anti-windup bound
- it uses an unwrapped phase delta, so crossing the `±π` boundary can create a discontinuous large error
- it allows adaptive gain growth without any clamp

## Fix implemented

The bounded controller in `uct/scenario_c.py` now:

- computes phase error with `atan2(sin(Δθ), cos(Δθ))`
- clamps the integral state to a fixed anti-windup bound
- damps the integral state when measurement confidence is low during jamming
- clamps adaptive gain scaling and the final control effort

## Validation method

- targeted regression tests: `python -m unittest discover -s tests -v`
- deterministic reference sweep: `python examples/uct_simulator.py --seeds 20`

## Validation summary

Using the new deterministic harness with `20` seeds (`t = 5.0 s`, `dt = 100 µs`, jam from `3.5 s` to `4.0 s`):

| Metric | Result |
| --- | --- |
| Stable bounded runs | `20 / 20` |
| Mean time to lock | `0.36905 s` |
| Worst time to lock | `0.48660 s` |
| Mean jam-window peak error | `0.04299 rad` |
| Worst jam-window peak error | `0.08928 rad` |
| Recovery after jam | `0.0 s` in the harness (lock held through the jam window) |

For comparison, the recreated unsafe controller on seed `3` drove gain scale to `18.5x`, control effort to `524.74`, and jam-window error to `1.879 rad`.

## Task 2 status

Task 2 was executed **partially**.

This branch adds the missing runnable harness needed to perform deterministic multi-seed stability checks, but the full pulsar-assisted Kuramoto coupling engine described in the issue is not present in this repository yet. The new sweep validates Scenario C PI-loop stability across perturbed/jammed seeds and prepares the repo for a broader convergence/resilience sweep once the larger simulation engine exists.
