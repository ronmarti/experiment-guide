import unittest
from unittest.mock import Mock, patch

from experiment.model.project import blank_project
from experiment.services.optimization import AxOptimizer
from experiment.services.persistence import ProjectFiles
from experiment.services.run_table import RunTableService
from experiment.services.runs import RunService, read_max_runs
from experiment.services.validation import ProjectValidator


class ReadMaxRunsTests(unittest.TestCase):
    def test_unset_or_blank_means_unlimited(self):
        self.assertIsNone(read_max_runs(None))
        self.assertIsNone(read_max_runs("  "))

    def test_positive_integer_is_the_limit(self):
        self.assertEqual(read_max_runs("25"), 25)

    def test_invalid_values_are_rejected(self):
        for value in ("0", "-3", "ten", "2.5"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "MAX_RUNS_PER_EXPERIMENT"):
                read_max_runs(value)


@patch("experiment.services.runs.MAX_RUNS_PER_EXPERIMENT", 2)
class RunLimitTests(unittest.TestCase):
    def setUp(self):
        self.project = blank_project("Test")
        self.project["parameters"] = [{"name": "x", "type": "continuous", "bounds": [0, 10]}]
        self.project["objective"] = {"name": "score", "direction": "maximize"}
        self.runs = RunService()

    def test_single_objective_runs_stop_at_limit(self):
        self.runs.add(self.project, {"x": 1, "score": 1})
        self.runs.add(self.project, {"x": 2, "score": 2})
        with self.assertRaisesRegex(ValueError, "limit of 2 runs"):
            self.runs.add(self.project, {"x": 3, "score": 3})
        self.assertEqual(len(self.project["runs"]), 2)

    def test_multi_objective_draft_cannot_become_a_run_past_limit(self):
        del self.project["objective"]
        self.project["objectives"] = [{"name": "score", "direction": "maximize"}]
        self.project["runs"] = [
            {"id": 1, "parameters": {"x": 1}, "results": {"score": 1}},
            {"id": 2, "parameters": {"x": 2}, "results": {"score": 2}},
        ]
        self.project["draft_runs"] = [{"id": "d", "parameters": {"x": 3}}]
        with self.assertRaisesRegex(ValueError, "limit of 2 runs"):
            self.runs.save(self.project, {"score": "3"}, draft_id="d")
        self.assertEqual(len(self.project["runs"]), 2)

    def test_editing_existing_run_at_limit_is_allowed(self):
        self.runs.add(self.project, {"x": 1, "score": 1})
        self.runs.add(self.project, {"x": 2, "score": 2})
        self.runs.save(self.project, "5", run_id=1)
        self.assertEqual(self.project["runs"][0]["objective"], 5)

    def test_csv_import_past_limit_changes_nothing(self):
        table = RunTableService(self.runs, ProjectFiles(ProjectValidator()), Mock(spec=AxOptimizer))
        with self.assertRaisesRegex(ValueError, "limit of 2 runs"):
            table.import_csv(self.project, b"x,score\n1,1\n2,2\n3,3\n")
        self.assertEqual(self.project["runs"], [])


if __name__ == "__main__":
    unittest.main()
