from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from dataclasses import asdict, dataclass
from typing import Iterable


def wrap_phase_error(delta: float) -> float:
    return math.atan2(math.sin(delta), math.cos(delta))


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


@dataclass(frozen=True)
class ControllerConfig:
    kp: float = 5.0
    ki: float = 1.4
    integral_limit: float = 0.45
    control_limit: float = 9.0
    gain_scale_min: float = 0.75
    gain_scale_max: float = 1.6
    jam_confidence_threshold: float = 0.35
    lock_error_radians: float = 0.10
    lock_window_seconds: float = 0.10


@dataclass(frozen=True)
class ScenarioConfig:
    duration_seconds: float = 5.0
    dt: float = 0.0001
    reference_rate_radians: float = 2.0 * math.pi
    jam_start_seconds: float = 3.5
    jam_duration_seconds: float = 0.5
    nominal_bias_radians: float = -0.22
    random_walk_std: float = 0.045
    perturbation_std: float = 0.01
    measurement_noise_std: float = 0.012
    jam_measurement_noise_std: float = 0.04


@dataclass(frozen=True)
class ScenarioResult:
    seed: int
    stable: bool
    bounded: bool
    lock_time_seconds: float | None
    recovery_time_seconds: float | None
    final_error_radians: float
    max_abs_error_radians: float
    jam_peak_error_radians: float
    max_abs_integral: float
    max_abs_control: float
    gain_scale_peak: float


@dataclass(frozen=True)
class SweepSummary:
    seeds: list[int]
    stable_runs: int
    total_runs: int
    mean_lock_time_seconds: float | None
    max_lock_time_seconds: float | None
    mean_recovery_time_seconds: float | None
    max_recovery_time_seconds: float | None
    mean_jam_peak_error_radians: float
    max_jam_peak_error_radians: float
    results: list[ScenarioResult]


def _find_lock_time(
    errors: list[float],
    start_step: int,
    tolerance: float,
    window_steps: int,
    dt: float,
) -> float | None:
    consecutive = 0
    for index in range(start_step, len(errors)):
        if abs(errors[index]) <= tolerance:
            consecutive += 1
            if consecutive >= window_steps:
                return (index - window_steps + 1) * dt
        else:
            consecutive = 0
    return None


def simulate_scenario_c(
    seed: int,
    *,
    config: ScenarioConfig | None = None,
    controller: ControllerConfig | None = None,
    safe_controller: bool = True,
) -> ScenarioResult:
    config = config or ScenarioConfig()
    controller = controller or ControllerConfig()
    rng = random.Random(seed)
    total_steps = int(config.duration_seconds / config.dt)
    jam_start_step = int(config.jam_start_seconds / config.dt)
    jam_end_step = int((config.jam_start_seconds + config.jam_duration_seconds) / config.dt)
    lock_window_steps = max(1, int(controller.lock_window_seconds / config.dt))

    reference_phase = 0.0
    node_phase = rng.uniform(-math.pi, math.pi)
    drift_bias = config.nominal_bias_radians + rng.uniform(-0.12, 0.12)
    integral = 0.0
    last_measurement = wrap_phase_error(reference_phase)
    growth = 1.0

    errors: list[float] = []
    jam_errors: list[float] = []
    max_abs_error = 0.0
    max_abs_integral = 0.0
    max_abs_control = 0.0
    gain_scale_peak = 0.0

    for step in range(total_steps):
        reference_phase += config.reference_rate_radians * config.dt
        drift_bias += rng.gauss(0.0, config.random_walk_std) * config.dt
        disturbance = rng.gauss(0.0, config.perturbation_std)

        jammed = jam_start_step <= step < jam_end_step
        confidence = 0.15 if jammed else 1.0
        measurement_noise = (
            config.jam_measurement_noise_std if jammed else config.measurement_noise_std
        )

        if jammed:
            last_measurement = wrap_phase_error(
                last_measurement
                + (config.reference_rate_radians * config.dt)
                + (rng.gauss(0.0, measurement_noise) * math.sqrt(config.dt))
            )
        else:
            last_measurement = wrap_phase_error(reference_phase + rng.gauss(0.0, measurement_noise))

        observed_node_phase = wrap_phase_error(node_phase)
        raw_error = last_measurement - observed_node_phase
        error = wrap_phase_error(raw_error) if safe_controller else raw_error

        if safe_controller:
            gain_scale = clamp(
                1.0 + (abs(error) / math.pi) + (1.0 - confidence),
                controller.gain_scale_min,
                controller.gain_scale_max,
            )
            if confidence >= controller.jam_confidence_threshold:
                integral = clamp(
                    integral + error * config.dt,
                    -controller.integral_limit,
                    controller.integral_limit,
                )
            else:
                integral *= 0.995
            proportional = controller.kp * gain_scale * error
            integral_term = controller.ki * gain_scale * integral
            control = clamp(
                proportional + integral_term,
                -controller.control_limit,
                controller.control_limit,
            )
        else:
            growth += 0.00035
            gain_scale = growth
            integral += error * config.dt
            control = (controller.kp * gain_scale * error) + (controller.ki * gain_scale * integral)

        node_phase += (config.reference_rate_radians + drift_bias + disturbance + control) * config.dt
        tracking_error = wrap_phase_error(reference_phase - node_phase)

        errors.append(tracking_error)
        max_abs_error = max(max_abs_error, abs(tracking_error))
        max_abs_integral = max(max_abs_integral, abs(integral))
        max_abs_control = max(max_abs_control, abs(control))
        gain_scale_peak = max(gain_scale_peak, gain_scale)
        if jammed:
            jam_errors.append(abs(tracking_error))

    bounded = (
        math.isfinite(max_abs_error)
        and math.isfinite(max_abs_integral)
        and math.isfinite(max_abs_control)
        and max_abs_error <= math.pi
        and (safe_controller or max_abs_error < 2.5 * math.pi)
    )
    lock_time = _find_lock_time(
        errors,
        start_step=0,
        tolerance=controller.lock_error_radians,
        window_steps=lock_window_steps,
        dt=config.dt,
    )
    recovery_absolute = _find_lock_time(
        errors,
        start_step=jam_end_step,
        tolerance=controller.lock_error_radians,
        window_steps=lock_window_steps,
        dt=config.dt,
    )
    recovery_time = (
        None if recovery_absolute is None else recovery_absolute - (jam_end_step * config.dt)
    )
    stable = safe_controller and bounded and lock_time is not None and recovery_time is not None

    return ScenarioResult(
        seed=seed,
        stable=stable,
        bounded=bounded,
        lock_time_seconds=lock_time,
        recovery_time_seconds=recovery_time,
        final_error_radians=errors[-1],
        max_abs_error_radians=max_abs_error,
        jam_peak_error_radians=max(jam_errors) if jam_errors else 0.0,
        max_abs_integral=max_abs_integral,
        max_abs_control=max_abs_control,
        gain_scale_peak=gain_scale_peak,
    )


def run_scenario_c_sweep(
    seeds: Iterable[int],
    *,
    config: ScenarioConfig | None = None,
    controller: ControllerConfig | None = None,
    safe_controller: bool = True,
) -> SweepSummary:
    results = [
        simulate_scenario_c(
            seed,
            config=config,
            controller=controller,
            safe_controller=safe_controller,
        )
        for seed in seeds
    ]
    stable_results = [result for result in results if result.stable]
    lock_times = [result.lock_time_seconds for result in stable_results if result.lock_time_seconds is not None]
    recovery_times = [
        result.recovery_time_seconds
        for result in stable_results
        if result.recovery_time_seconds is not None
    ]
    jam_peaks = [result.jam_peak_error_radians for result in results]

    return SweepSummary(
        seeds=list(seeds),
        stable_runs=len(stable_results),
        total_runs=len(results),
        mean_lock_time_seconds=statistics.mean(lock_times) if lock_times else None,
        max_lock_time_seconds=max(lock_times) if lock_times else None,
        mean_recovery_time_seconds=statistics.mean(recovery_times) if recovery_times else None,
        max_recovery_time_seconds=max(recovery_times) if recovery_times else None,
        mean_jam_peak_error_radians=statistics.mean(jam_peaks) if jam_peaks else 0.0,
        max_jam_peak_error_radians=max(jam_peaks) if jam_peaks else 0.0,
        results=results,
    )


def _summary_to_dict(summary: SweepSummary) -> dict[str, object]:
    return {
        "seeds": summary.seeds,
        "stable_runs": summary.stable_runs,
        "total_runs": summary.total_runs,
        "mean_lock_time_seconds": summary.mean_lock_time_seconds,
        "max_lock_time_seconds": summary.max_lock_time_seconds,
        "mean_recovery_time_seconds": summary.mean_recovery_time_seconds,
        "max_recovery_time_seconds": summary.max_recovery_time_seconds,
        "mean_jam_peak_error_radians": summary.mean_jam_peak_error_radians,
        "max_jam_peak_error_radians": summary.max_jam_peak_error_radians,
        "results": [asdict(result) for result in summary.results],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Scenario C PI-loop validation sweep.")
    parser.add_argument("--seeds", type=int, default=20, help="Number of deterministic seeds to simulate.")
    parser.add_argument(
        "--unsafe",
        action="store_true",
        help="Run the recreated unsafe controller instead of the bounded controller.",
    )
    args = parser.parse_args()

    summary = run_scenario_c_sweep(range(args.seeds), safe_controller=not args.unsafe)
    print(json.dumps(_summary_to_dict(summary), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
