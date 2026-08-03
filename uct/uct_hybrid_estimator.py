"""Reference 3-tier UCT hybrid state estimator and Monte Carlo simulator.

This module is intentionally a reference engineering model. It provides a
production-style code layout, configurable noise models, and repeatable Monte
Carlo runs, but it does not claim flight certification or orbital truth-model
fidelity.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from dataclasses import asdict, dataclass, field
from itertools import combinations
from typing import Sequence

SECONDS_PER_DAY = 24.0 * 60.0 * 60.0
TWO_PI = 2.0 * math.pi


@dataclass(frozen=True)
class ClockModel:
    name: str
    initial_offset_sigma_s: float
    initial_frequency_sigma_sps: float
    initial_aging_sigma_sps2: float
    frequency_random_walk_sigma_sps: float
    aging_random_walk_sigma_sps2: float
    isl_noise_sigma_s: float
    isl_jam_noise_scale: float
    pulsar_phase_noise_sigma_rad: float
    tier2_offset_gain: float
    tier2_frequency_gain: float
    tier3_offset_gain: float
    tier3_frequency_gain: float


CLOCK_MODELS = {
    "DSAC": ClockModel(
        name="DSAC",
        initial_offset_sigma_s=2.5e-6,
        initial_frequency_sigma_sps=5.0e-12,
        initial_aging_sigma_sps2=6.0e-18,
        frequency_random_walk_sigma_sps=8.0e-14,
        aging_random_walk_sigma_sps2=2.0e-18,
        isl_noise_sigma_s=6.0e-9,
        isl_jam_noise_scale=8.0,
        pulsar_phase_noise_sigma_rad=2.0e-5,
        tier2_offset_gain=0.025,
        tier2_frequency_gain=0.0008,
        tier3_offset_gain=0.75,
        tier3_frequency_gain=0.4,
    ),
    "CSAC": ClockModel(
        name="CSAC",
        initial_offset_sigma_s=9.0e-6,
        initial_frequency_sigma_sps=5.5e-11,
        initial_aging_sigma_sps2=4.0e-17,
        frequency_random_walk_sigma_sps=6.0e-13,
        aging_random_walk_sigma_sps2=1.0e-17,
        isl_noise_sigma_s=1.5e-8,
        isl_jam_noise_scale=14.0,
        pulsar_phase_noise_sigma_rad=6.0e-5,
        tier2_offset_gain=0.018,
        tier2_frequency_gain=0.0005,
        tier3_offset_gain=0.58,
        tier3_frequency_gain=0.25,
    ),
}


@dataclass(frozen=True)
class UCTHybridEstimatorConfig:
    num_nodes: int = 7
    duration_seconds: float = 30.0 * SECONDS_PER_DAY
    time_step_seconds: float = 300.0
    reanchor_cadence_seconds: float = 6.0 * 60.0 * 60.0
    clock_class: str = "DSAC"
    pulsar_period_seconds: float = 0.033
    jam_start_seconds: float | None = 12.0 * SECONDS_PER_DAY
    jam_duration_seconds: float = 2.0 * SECONDS_PER_DAY
    disable_isl_during_jam: bool = False

    def clock_model(self) -> ClockModel:
        try:
            return CLOCK_MODELS[self.clock_class.upper()]
        except KeyError as exc:  # pragma: no cover - argparse protects this in CLI use.
            raise ValueError(f"Unsupported clock class: {self.clock_class}") from exc


@dataclass
class NodeTruth:
    offset_s: float
    frequency_error_sps: float
    aging_sps2: float


@dataclass
class NodeEstimate:
    offset_s: float
    frequency_error_sps: float


@dataclass
class TrialSummary:
    clock_class: str
    seed: int
    duration_seconds: float
    initial_mean_abs_time_error_ns: float
    final_mean_abs_time_error_ns: float
    max_abs_time_error_ns: float
    final_rms_relative_time_error_ns: float
    max_relative_time_error_ns: float
    jam_window_max_abs_time_error_ns: float
    time_of_peak_abs_error_seconds: float
    pulsar_updates: int
    jammed_steps: int
    blackout_steps: int
    post_jam_reanchor_updates: int
    time_history_seconds: list[float] = field(default_factory=list)
    mean_abs_error_history_ns: list[float] = field(default_factory=list)

    @property
    def converged(self) -> bool:
        return self.final_mean_abs_time_error_ns < self.initial_mean_abs_time_error_ns


@dataclass
class MonteCarloSummary:
    clock_class: str
    trial_count: int
    duration_seconds: float
    mean_final_abs_time_error_ns: float
    worst_final_abs_time_error_ns: float
    mean_final_relative_time_error_ns: float
    worst_jam_window_abs_time_error_ns: float
    mean_peak_abs_time_error_ns: float
    trial_summaries: list[TrialSummary] = field(default_factory=list)


def wrap_phase(angle_rad: float) -> float:
    """Wrap an angle to [-pi, pi)."""

    return math.atan2(math.sin(angle_rad), math.cos(angle_rad))


def wrapped_phase_residual(measured_phase_rad: float, estimated_phase_rad: float) -> float:
    """Return the shortest-arc residual between measured and estimated phase."""

    return wrap_phase(measured_phase_rad - estimated_phase_rad)


class UCTHybridEstimator:
    """Reference three-tier estimator for absolute and relative swarm timing."""

    def __init__(self, config: UCTHybridEstimatorConfig, seed: int = 0):
        self.config = config
        self.clock_model = config.clock_model()
        self.seed = seed
        self.rng = random.Random(seed)
        self.truth_states: list[NodeTruth] = []
        self.estimate_states: list[NodeEstimate] = []
        self.time_history_seconds: list[float] = []
        self.mean_abs_error_history_ns: list[float] = []
        self.jammed_steps = 0
        self.blackout_steps = 0
        self.pulsar_updates = 0
        self.post_jam_reanchor_updates = 0
        self._initialize_states()

    def _initialize_states(self) -> None:
        offset_spread = self.clock_model.initial_offset_sigma_s
        freq_spread = self.clock_model.initial_frequency_sigma_sps
        aging_spread = self.clock_model.initial_aging_sigma_sps2
        for _ in range(self.config.num_nodes):
            truth = NodeTruth(
                offset_s=self.rng.gauss(0.0, offset_spread),
                frequency_error_sps=self.rng.gauss(0.0, freq_spread),
                aging_sps2=self.rng.gauss(0.0, aging_spread),
            )
            estimate = NodeEstimate(
                offset_s=truth.offset_s + self.rng.gauss(0.0, offset_spread * 0.9 + 5.0e-7),
                frequency_error_sps=truth.frequency_error_sps
                + self.rng.gauss(0.0, freq_spread * 0.6 + 2.0e-12),
            )
            self.truth_states.append(truth)
            self.estimate_states.append(estimate)

    def run(self) -> TrialSummary:
        dt = self.config.time_step_seconds
        if dt <= 0.0:
            raise ValueError("time_step_seconds must be positive")
        if self.config.reanchor_cadence_seconds < dt:
            raise ValueError("reanchor_cadence_seconds must be >= time_step_seconds")

        self._record_metrics(0.0)
        next_reanchor_time = self.config.reanchor_cadence_seconds
        step_count = max(1, int(math.ceil(self.config.duration_seconds / dt)))
        jam_end = self._jam_end_time()

        for step in range(1, step_count + 1):
            current_time = min(step * dt, self.config.duration_seconds)
            jammed = self._is_jammed(current_time)
            if jammed:
                self.jammed_steps += 1
                if self.config.disable_isl_during_jam:
                    self.blackout_steps += 1

            self._propagate_local_clocks(dt)
            self._apply_isl_updates(dt, jammed)

            if current_time + 1.0e-9 >= next_reanchor_time:
                if not jammed:
                    self._apply_pulsar_updates(dt)
                    self.pulsar_updates += 1
                    if jam_end is not None and current_time >= jam_end:
                        self.post_jam_reanchor_updates += 1
                next_reanchor_time += self.config.reanchor_cadence_seconds

            self._record_metrics(current_time)

        max_abs_error_ns = max(self.mean_abs_error_history_ns)
        peak_index = self.mean_abs_error_history_ns.index(max_abs_error_ns)
        final_rel_rms, max_rel_ns = self._relative_error_metrics_ns()
        return TrialSummary(
            clock_class=self.clock_model.name,
            seed=self.seed,
            duration_seconds=self.config.duration_seconds,
            initial_mean_abs_time_error_ns=self.mean_abs_error_history_ns[0],
            final_mean_abs_time_error_ns=self.mean_abs_error_history_ns[-1],
            max_abs_time_error_ns=max_abs_error_ns,
            final_rms_relative_time_error_ns=final_rel_rms,
            max_relative_time_error_ns=max_rel_ns,
            jam_window_max_abs_time_error_ns=self._jam_window_peak_ns(),
            time_of_peak_abs_error_seconds=self.time_history_seconds[peak_index],
            pulsar_updates=self.pulsar_updates,
            jammed_steps=self.jammed_steps,
            blackout_steps=self.blackout_steps,
            post_jam_reanchor_updates=self.post_jam_reanchor_updates,
            time_history_seconds=list(self.time_history_seconds),
            mean_abs_error_history_ns=list(self.mean_abs_error_history_ns),
        )

    def _propagate_local_clocks(self, dt: float) -> None:
        sqrt_dt = math.sqrt(dt)
        freq_walk = self.clock_model.frequency_random_walk_sigma_sps * sqrt_dt
        aging_walk = self.clock_model.aging_random_walk_sigma_sps2 * sqrt_dt
        for truth, estimate in zip(self.truth_states, self.estimate_states):
            truth.frequency_error_sps += truth.aging_sps2 * dt + self.rng.gauss(0.0, freq_walk)
            truth.aging_sps2 += self.rng.gauss(0.0, aging_walk)
            truth.offset_s += truth.frequency_error_sps * dt
            estimate.offset_s += estimate.frequency_error_sps * dt

    def _apply_isl_updates(self, dt: float, jammed: bool) -> None:
        if jammed and self.config.disable_isl_during_jam:
            return

        noise_sigma = self.clock_model.isl_noise_sigma_s
        if jammed:
            noise_sigma *= self.clock_model.isl_jam_noise_scale

        offset_gain = self.clock_model.tier2_offset_gain
        frequency_gain = self.clock_model.tier2_frequency_gain / dt
        for left_index, right_index in combinations(range(self.config.num_nodes), 2):
            left_truth = self.truth_states[left_index]
            right_truth = self.truth_states[right_index]
            left_estimate = self.estimate_states[left_index]
            right_estimate = self.estimate_states[right_index]

            measured_relative_time = (
                right_truth.offset_s
                - left_truth.offset_s
                + self.rng.gauss(0.0, noise_sigma)
            )
            estimated_relative_time = right_estimate.offset_s - left_estimate.offset_s
            residual = measured_relative_time - estimated_relative_time

            offset_correction = offset_gain * residual
            frequency_correction = frequency_gain * residual
            left_estimate.offset_s -= 0.5 * offset_correction
            right_estimate.offset_s += 0.5 * offset_correction
            left_estimate.frequency_error_sps -= 0.5 * frequency_correction
            right_estimate.frequency_error_sps += 0.5 * frequency_correction

    def _apply_pulsar_updates(self, dt: float) -> None:
        period = self.config.pulsar_period_seconds
        frequency_gain = self.clock_model.tier3_frequency_gain / self.config.reanchor_cadence_seconds
        for truth, estimate in zip(self.truth_states, self.estimate_states):
            measured_phase = (
                truth.offset_s / period * TWO_PI
                + self.rng.gauss(0.0, self.clock_model.pulsar_phase_noise_sigma_rad)
            )
            estimated_phase = estimate.offset_s / period * TWO_PI
            residual_phase = wrapped_phase_residual(measured_phase, estimated_phase)
            residual_time = residual_phase / TWO_PI * period
            estimate.offset_s += self.clock_model.tier3_offset_gain * residual_time
            estimate.frequency_error_sps += frequency_gain * residual_time

    def _record_metrics(self, current_time: float) -> None:
        abs_errors = [
            abs(estimate.offset_s - truth.offset_s) * 1.0e9
            for truth, estimate in zip(self.truth_states, self.estimate_states)
        ]
        mean_abs_error_ns = sum(abs_errors) / len(abs_errors)
        self.time_history_seconds.append(current_time)
        self.mean_abs_error_history_ns.append(mean_abs_error_ns)

    def _relative_error_metrics_ns(self) -> tuple[float, float]:
        relative_errors_ns = [
            abs(
                (self.estimate_states[right].offset_s - self.estimate_states[left].offset_s)
                - (self.truth_states[right].offset_s - self.truth_states[left].offset_s)
            )
            * 1.0e9
            for left, right in combinations(range(self.config.num_nodes), 2)
        ]
        mean_square = sum(value * value for value in relative_errors_ns) / len(relative_errors_ns)
        return math.sqrt(mean_square), max(relative_errors_ns)

    def _jam_window_peak_ns(self) -> float:
        if self.config.jam_start_seconds is None or self.config.jam_duration_seconds <= 0.0:
            return 0.0
        peak = 0.0
        for time_s, error_ns in zip(self.time_history_seconds, self.mean_abs_error_history_ns):
            if self._is_jammed(time_s):
                peak = max(peak, error_ns)
        return peak

    def _is_jammed(self, current_time: float) -> bool:
        if self.config.jam_start_seconds is None or self.config.jam_duration_seconds <= 0.0:
            return False
        return self.config.jam_start_seconds <= current_time < self._jam_end_time()

    def _jam_end_time(self) -> float | None:
        if self.config.jam_start_seconds is None or self.config.jam_duration_seconds <= 0.0:
            return None
        return self.config.jam_start_seconds + self.config.jam_duration_seconds


def run_reference_trial(config: UCTHybridEstimatorConfig, seed: int = 0) -> TrialSummary:
    """Run a single deterministic reference trial."""

    return UCTHybridEstimator(config=config, seed=seed).run()


def run_monte_carlo(
    config: UCTHybridEstimatorConfig,
    trials: int = 8,
    seed: int = 0,
) -> MonteCarloSummary:
    """Run a deterministic Monte Carlo sweep and summarize the resulting metrics."""

    if trials <= 0:
        raise ValueError("trials must be positive")

    trial_summaries = [run_reference_trial(config=config, seed=seed + index) for index in range(trials)]
    mean_final_abs = sum(item.final_mean_abs_time_error_ns for item in trial_summaries) / trials
    worst_final_abs = max(item.final_mean_abs_time_error_ns for item in trial_summaries)
    mean_final_rel = sum(item.final_rms_relative_time_error_ns for item in trial_summaries) / trials
    worst_jam_peak = max(item.jam_window_max_abs_time_error_ns for item in trial_summaries)
    mean_peak_abs = sum(item.max_abs_time_error_ns for item in trial_summaries) / trials
    return MonteCarloSummary(
        clock_class=config.clock_model().name,
        trial_count=trials,
        duration_seconds=config.duration_seconds,
        mean_final_abs_time_error_ns=mean_final_abs,
        worst_final_abs_time_error_ns=worst_final_abs,
        mean_final_relative_time_error_ns=mean_final_rel,
        worst_jam_window_abs_time_error_ns=worst_jam_peak,
        mean_peak_abs_time_error_ns=mean_peak_abs,
        trial_summaries=trial_summaries,
    )


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clock-class", choices=sorted(CLOCK_MODELS), default="DSAC")
    parser.add_argument("--trials", type=int, default=4)
    parser.add_argument("--days", type=float, default=30.0)
    parser.add_argument("--step-seconds", type=float, default=300.0)
    parser.add_argument("--reanchor-hours", type=float, default=6.0)
    parser.add_argument("--jam-start-days", type=float, default=12.0)
    parser.add_argument("--jam-duration-days", type=float, default=2.0)
    parser.add_argument("--disable-isl-during-jam", action="store_true")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    return parser.parse_args(argv)


def _format_summary(summary: MonteCarloSummary) -> str:
    lines = [
        f"UCT hybrid estimator reference run ({summary.clock_class}, {summary.trial_count} trials)",
        f"Duration: {summary.duration_seconds / SECONDS_PER_DAY:.1f} days",
        f"Mean final absolute error: {summary.mean_final_abs_time_error_ns:.2f} ns",
        f"Worst final absolute error: {summary.worst_final_abs_time_error_ns:.2f} ns",
        f"Mean final relative RMS error: {summary.mean_final_relative_time_error_ns:.2f} ns",
        f"Worst jam-window absolute error: {summary.worst_jam_window_abs_time_error_ns:.2f} ns",
        f"Mean peak absolute error: {summary.mean_peak_abs_time_error_ns:.2f} ns",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    config = UCTHybridEstimatorConfig(
        duration_seconds=args.days * SECONDS_PER_DAY,
        time_step_seconds=args.step_seconds,
        reanchor_cadence_seconds=args.reanchor_hours * 60.0 * 60.0,
        clock_class=args.clock_class,
        jam_start_seconds=args.jam_start_days * SECONDS_PER_DAY,
        jam_duration_seconds=args.jam_duration_days * SECONDS_PER_DAY,
        disable_isl_during_jam=args.disable_isl_during_jam,
    )
    summary = run_monte_carlo(config=config, trials=args.trials, seed=args.seed)
    if args.json:
        print(json.dumps(asdict(summary), indent=2))
    else:
        print(_format_summary(summary))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
