import contextlib
import io
import random
import unittest

from algo_race import cli
from algo_race.algorithms import ALGORITHMS, Stats
from algo_race.race import SCENARIOS, Race, make_data
from algo_race.render import bars, frame, table


def run_algorithm(name, data):
    a = list(data)
    stats = Stats()
    ticks = sum(1 for _ in ALGORITHMS[name](a, stats))
    return a, stats, ticks


class AlgorithmTests(unittest.TestCase):
    def test_every_algorithm_sorts_many_inputs(self):
        rng = random.Random(7)
        inputs = [[], [1], [2, 1], [1, 1, 1], [3, 1, 2], list(range(20)), list(range(20, 0, -1))]
        inputs += [[rng.randint(0, 9) for _ in range(rng.randint(0, 60))] for _ in range(60)]
        for name in ALGORITHMS:
            for data in inputs:
                with self.subTest(algorithm=name, data=data):
                    result, _, _ = run_algorithm(name, data)
                    self.assertEqual(result, sorted(data))

    def test_ticks_equal_comparisons_plus_writes(self):
        data = make_data("random", 50, 3)
        for name in ALGORITHMS:
            with self.subTest(algorithm=name):
                _, stats, ticks = run_algorithm(name, data)
                self.assertEqual(ticks, stats.cmp + stats.writes)

    def test_sorted_input_costs(self):
        data = list(range(1, 41))
        _, _, bubble = run_algorithm("bubble", data)
        _, _, insertion = run_algorithm("insertion", data)
        self.assertEqual(bubble, 39)        # one pass, no swaps
        self.assertEqual(insertion, 39)     # one comparison per item, no writes

    def test_selection_sort_always_compares_n_choose_2(self):
        for data in (list(range(30)), list(range(30, 0, -1))):
            _, stats, _ = run_algorithm("selection", data)
            self.assertEqual(stats.cmp, 30 * 29 // 2)

    def test_quicksort_is_quadratic_on_sorted_input(self):
        _, stats, _ = run_algorithm("quick", list(range(1, 61)))
        self.assertEqual(stats.cmp, 60 * 59 // 2)


class ScenarioTests(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(make_data("sorted", 5, 1), [1, 2, 3, 4, 5])
        self.assertEqual(make_data("reversed", 5, 1), [5, 4, 3, 2, 1])
        self.assertEqual(sorted(make_data("random", 30, 1)), list(range(1, 31)))
        self.assertLessEqual(len(set(make_data("few-unique", 50, 1))), 4)

    def test_nearly_sorted_is_close_to_sorted(self):
        data = make_data("nearly-sorted", 100, 2)
        out_of_place = sum(1 for i, v in enumerate(data) if v != i + 1)
        self.assertGreater(out_of_place, 0)
        self.assertLessEqual(out_of_place, 22)

    def test_seed_makes_it_repeatable(self):
        for scenario in SCENARIOS:
            self.assertEqual(make_data(scenario, 40, 5), make_data(scenario, 40, 5))
        self.assertNotEqual(make_data("random", 40, 5), make_data("random", 40, 6))

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            make_data("zigzag", 5, 1)
        with self.assertRaises(ValueError):
            make_data("random", -1, 1)
        self.assertEqual(make_data("random", 0, 1), [])


class RaceTests(unittest.TestCase):
    def test_all_runners_finish_sorted(self):
        race = Race(list(ALGORITHMS), make_data("random", 40, 1))
        race.run()
        self.assertTrue(race.finished)
        self.assertTrue(all(r.sorted_ok for r in race.runners))

    def test_input_is_not_modified_and_runners_are_independent(self):
        data = make_data("random", 20, 1)
        copy = list(data)
        race = Race(["bubble", "quick"], data)
        race.run()
        self.assertEqual(data, copy)
        self.assertIsNot(race.runners[0].data, race.runners[1].data)

    def test_results_rank_by_ticks_then_order_given(self):
        race = Race(["bubble", "insertion"], list(range(1, 11)))
        race.run()
        ranked = [r.name for r in race.results()]
        self.assertEqual(ranked, ["bubble", "insertion"])   # equal ticks: given order wins
        race2 = Race(["bubble", "quick"], make_data("random", 40, 1))
        race2.run()
        self.assertEqual(race2.results()[0].name, "quick")

    def test_finish_order_matches_tick_counts(self):
        race = Race(["bubble", "merge", "quick"], make_data("random", 40, 1))
        race.run()
        by_ticks = [r.name for r in race.results()]
        self.assertEqual(race.finish_order, by_ticks)

    def test_run_until_stops_early(self):
        race = Race(["bubble"], make_data("random", 40, 1))
        race.run(until=10)
        self.assertEqual(race.tick, 10)
        self.assertFalse(race.finished)

    def test_empty_input_finishes_immediately(self):
        race = Race(["bubble", "merge"], [])
        race.run()
        self.assertTrue(race.finished)
        self.assertEqual([r.ticks for r in race.runners], [0, 0])

    def test_rejects_unknown_or_repeated_algorithms(self):
        with self.assertRaises(ValueError):
            Race(["bogosort"], [1, 2])
        with self.assertRaises(ValueError):
            Race(["bubble", "bubble"], [1, 2])


class RenderTests(unittest.TestCase):
    def test_bars_scale_to_the_height(self):
        # two rows of eight eighths each: 1 is a thin sliver, 4 fills exactly one row, 8 fills both
        rows = bars([1, 4, 8], 8, 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1], "▂██")
        self.assertEqual(rows[0], "  █")

    def test_bars_with_zero_max_do_not_crash(self):
        self.assertEqual(bars([0, 0], 0, 1), ["  "])

    def test_frame_wraps_panels_to_the_terminal_width(self):
        race = Race(["bubble", "quick", "merge", "heap"], make_data("random", 24, 1))
        wide = frame(race, columns=200)
        narrow = frame(race, columns=60)
        self.assertLess(len(wide.splitlines()), len(narrow.splitlines()))
        self.assertTrue(all(len(line) <= 200 for line in wide.splitlines()))

    def test_table_marks_unfinished_runners(self):
        race = Race(["bubble", "quick"], make_data("random", 30, 1))
        race.run(until=5)
        text = table(race)
        self.assertIn("running", text)
        self.assertNotIn(" yes", text)

    def test_table_after_a_full_race(self):
        race = Race(["bubble", "quick"], make_data("random", 30, 1))
        race.run()
        lines = table(race).splitlines()
        self.assertTrue(lines[2].split()[1] == "quick")
        self.assertTrue(all(line.split()[-1] == "yes" for line in lines[2:]))


class CliTests(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(list(argv), out=out)
        return code, out.getvalue()

    def test_report_prints_ranking_and_exits_zero(self):
        code, text = self.run_cli("--report", "-n", "30", "--algos", "bubble,quick")
        self.assertEqual(code, 0)
        self.assertIn("quick", text)
        self.assertIn("rank", text)

    def test_default_when_not_a_terminal_is_report_only(self):
        code, text = self.run_cli("-n", "20", "--algos", "merge,heap")
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b[", text)

    def test_snapshot_shows_a_frame_and_a_table(self):
        code, text = self.run_cli("--snapshot", "30", "-n", "20", "--algos", "bubble,quick", "--no-color")
        self.assertEqual(code, 0)
        self.assertIn("30 ticks, running", text)
        self.assertIn("running", text.splitlines()[-1])

    def test_same_seed_gives_same_output(self):
        a = self.run_cli("--report", "--seed", "9")
        b = self.run_cli("--report", "--seed", "9")
        self.assertEqual(a, b)

    def test_list(self):
        code, text = self.run_cli("--list")
        self.assertEqual(code, 0)
        self.assertIn("bubble", text)
        self.assertIn("nearly-sorted", text)

    def test_bad_arguments_exit_two(self):
        self.assertEqual(self.run_cli("--algos", "bogosort")[0], 2)
        self.assertEqual(self.run_cli("-n", "0")[0], 2)
        self.assertEqual(self.run_cli("-n", "1000")[0], 2)
        self.assertEqual(self.run_cli("--fps", "0")[0], 2)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["--scenario", "zigzag"], out=io.StringIO())


if __name__ == "__main__":
    unittest.main()
