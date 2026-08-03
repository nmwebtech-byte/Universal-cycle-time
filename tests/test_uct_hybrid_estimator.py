import math
import unittest

from uct.uct_hybrid_estimator import (
    SECONDS_PER_DAY,
    UCTHybridEstimatorConfig,
    run_monte_carlo,
    run_reference_trial,
    wrapped_phase_residual,
)


class WrappedPhaseResidualTests(unittest.TestCase):
    def test_shortest_arc_residual_crosses_phase_boundary(self) -> None:
        residual = wrapped_phase_residual(math.radians(-179.0), math.radians(179.0))
        self.assertAlmostEqual(residual, math.radians(2.0), places=7)

        residual = wrapped_phase_residual(math.radians(179.0), math.radians(-179.0))
        self.assertAlmostEqual(residual, math.radians(-2.0), places=7)


class HybridEstimatorReferenceTests(unittest.TestCase):
    def test_reference_trial_converges_under_nominal_updates(self) -> None:
        config = UCTHybridEstimatorConfig(
            duration_seconds=2.0 * SECONDS_PER_DAY,
            time_step_seconds=120.0,
            reanchor_cadence_seconds=1800.0,
            clock_class="DSAC",
            jam_start_seconds=None,
            jam_duration_seconds=0.0,
        )

        result = run_reference_trial(config, seed=7)

        self.assertTrue(result.converged)
        self.assertLess(result.final_mean_abs_time_error_ns, result.initial_mean_abs_time_error_ns)
        self.assertLess(result.final_mean_abs_time_error_ns, 2_000.0)
        self.assertLess(result.final_rms_relative_time_error_ns, 1_000.0)

    def test_jamming_blackout_recovers_after_reanchor_returns(self) -> None:
        config = UCTHybridEstimatorConfig(
            duration_seconds=3.0 * SECONDS_PER_DAY,
            time_step_seconds=300.0,
            reanchor_cadence_seconds=3600.0,
            clock_class="DSAC",
            jam_start_seconds=SECONDS_PER_DAY,
            jam_duration_seconds=0.5 * SECONDS_PER_DAY,
            disable_isl_during_jam=True,
        )

        result = run_reference_trial(config, seed=11)

        self.assertGreater(result.jammed_steps, 0)
        self.assertGreater(result.blackout_steps, 0)
        self.assertGreater(result.post_jam_reanchor_updates, 0)
        self.assertGreater(result.jam_window_max_abs_time_error_ns, result.final_mean_abs_time_error_ns)
        self.assertLess(result.final_mean_abs_time_error_ns, 25_000.0)

    def test_dsac_baseline_is_tighter_than_csac_baseline(self) -> None:
        dsac_config = UCTHybridEstimatorConfig(
            duration_seconds=2.0 * SECONDS_PER_DAY,
            time_step_seconds=180.0,
            reanchor_cadence_seconds=3600.0,
            clock_class="DSAC",
            jam_start_seconds=0.75 * SECONDS_PER_DAY,
            jam_duration_seconds=0.25 * SECONDS_PER_DAY,
        )
        csac_config = UCTHybridEstimatorConfig(
            duration_seconds=2.0 * SECONDS_PER_DAY,
            time_step_seconds=180.0,
            reanchor_cadence_seconds=3600.0,
            clock_class="CSAC",
            jam_start_seconds=0.75 * SECONDS_PER_DAY,
            jam_duration_seconds=0.25 * SECONDS_PER_DAY,
        )

        dsac = run_monte_carlo(dsac_config, trials=3, seed=21)
        csac = run_monte_carlo(csac_config, trials=3, seed=21)

        self.assertLess(dsac.mean_final_abs_time_error_ns, csac.mean_final_abs_time_error_ns)
        self.assertLess(dsac.mean_final_relative_time_error_ns, csac.mean_final_relative_time_error_ns)


if __name__ == "__main__":
    unittest.main()
