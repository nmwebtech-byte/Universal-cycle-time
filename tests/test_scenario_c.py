import math
import unittest

from uct.scenario_c import ControllerConfig, run_scenario_c_sweep, simulate_scenario_c, wrap_phase_error


class ScenarioCTest(unittest.TestCase):
    def test_wrap_phase_error_uses_shortest_arc(self) -> None:
        wrapped = wrap_phase_error((math.pi - 0.02) - (-math.pi + 0.01))
        self.assertAlmostEqual(wrapped, -0.03, places=6)

    def test_safe_controller_remains_bounded_across_perturbed_runs(self) -> None:
        summary = run_scenario_c_sweep(range(8))
        self.assertEqual(summary.stable_runs, summary.total_runs)
        self.assertLess(summary.max_jam_peak_error_radians, 0.1)
        self.assertLess(summary.max_recovery_time_seconds or 0.0, 0.01)
        self.assertTrue(
            all(
                result.max_abs_integral <= (ControllerConfig().integral_limit + 1e-9)
                for result in summary.results
            )
        )

    def test_unsafe_controller_recreates_divergence_pattern(self) -> None:
        safe = simulate_scenario_c(seed=3)
        result = simulate_scenario_c(seed=3, safe_controller=False)
        self.assertGreater(result.jam_peak_error_radians, 1.5)
        self.assertGreater(result.max_abs_control, ControllerConfig().control_limit)
        self.assertGreater(result.gain_scale_peak, ControllerConfig().gain_scale_max)
        self.assertLess(safe.jam_peak_error_radians, 0.1)


if __name__ == "__main__":
    unittest.main()
