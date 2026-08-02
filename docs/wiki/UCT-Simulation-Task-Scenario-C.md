# UCT Simulation Task: Scenario C Stabilization & Monte Carlo Sweep

## Objective
Stabilize Scenario C in the Universal Cycle Time (UCT) simulation stack by diagnosing and fixing PI-loop divergence under perturbation/jamming, then run a multi-seed convergence and resilience sweep on the pulsar-assisted Kuramoto coupling engine.

## Priority Order
1. Diagnose and fix Scenario C PI-loop divergence.
2. Validate bounded/stable behavior across perturbed runs.
3. Execute the multi-seed Monte Carlo sweep only after Scenario C is stable.

## Task 1 — Diagnose & Fix Scenario C PI-Loop Divergence

### Root Cause Analysis
Trace the instability in Scenario C's PI-loop under state perturbations/jamming. Inspect specifically for:
- Integrator windup
- Phase wrapping discontinuities at `2π`
- Unconstrained gain growth
- Any state update path that permits runaway phase or control error accumulation

### Implementation Requirements
Apply the fix needed to maintain lock without runaway divergence. Candidate fixes include:
- Anti-windup bounds on the integrator state
- Proper phase-error unwrapping using `atan2(sin(Δθ), cos(Δθ))`
- Adaptive or clamped gain limits
- Saturation-aware correction logic

### Validation Requirements
Verify that the loop remains bounded and stable across perturbed runs. Include:
- Nominal run validation
- Perturbed/jammed run validation
- Evidence that lock is maintained or cleanly recovered without divergence

## Task 2 — Multi-Seed Convergence & Jamming Resilience Sweep

Run this only after Scenario C is stabilized.

### Runtime Requirements
- Total simulation time: `t >= 5.0 s`
- Time step: `dt <= 100 µs`
- Ensure the run duration is sufficient to move past pre-lock transient noise and capture steady-state locking behavior where `R → 1.0`

### Monte Carlo Sweep
Run `20–50` seeds and report:
1. Distribution of time-to-lock `t_lock` where `R(t) >= 0.95`
2. Transient trajectory behavior, especially depth and duration of mid-transient `R(t)` dips across randomized initial phase seeds
3. Post-lock jamming resilience by cutting Node 1's pulsar feed for `500 ms` after steady-state lock is achieved at `t = 3.5 s`

### Reported Metrics
Summarize:
- Time-to-lock statistics
- Dip frequency and severity
- Post-lock `R(t)` shift under jamming
- Recovery time after jamming
- Any seeds that fail to lock or show marginal stability

## Acceptance Criteria
- Scenario C PI-loop no longer diverges under targeted perturbation/jamming tests
- Stability fix is implemented in code and described clearly
- Monte Carlo sweep completes without loop blow-up
- Result summary includes quantitative lock, dip, and recovery metrics

## Deliverables
1. Root-cause diagnosis of Scenario C PI-loop divergence
2. Code-level fix with explanation
3. Summary table of multi-seed sweep results
4. Notes on any remaining edge cases or limitations
