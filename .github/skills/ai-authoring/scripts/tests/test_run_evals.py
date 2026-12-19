import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPT_DIR)

import run_evals


def _create_skill(root: Path, name: str, with_evals: bool = True, with_workflow: bool = True):
    sdir = root / name
    sdir.mkdir(parents=True, exist_ok=True)
    wf_ref = ""
    if with_workflow:
        (sdir / "workflows").mkdir(exist_ok=True)
        (sdir / "workflows" / "main.md").write_text("# Main workflow\n", encoding="utf-8")
        wf_ref = "\nRun `@workflows/main.md`.\n"
    (sdir / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: >\n  Sample {name}. Use when testing {name}.\n---\n# {name}\n{wf_ref}",
        encoding="utf-8",
    )
    if with_evals:
        (sdir / "evals").mkdir(exist_ok=True)
        triggers = [
            {
                "query": f"run {name} case {i}",
                "should_trigger": True,
                "expected_workflow": "workflows/main.md" if with_workflow else None,
            }
            for i in range(5)
        ]
        triggers += [
            {"query": f"unrelated other task {i}", "should_trigger": False, "expected_skill": "other-skill"}
            for i in range(5)
        ]
        for t in triggers:
            if t.get("expected_workflow") is None:
                t.pop("expected_workflow", None)
        evals = [
            {
                "id": i,
                "name": f"case-{i}",
                **({"workflow": "workflows/main.md"} if with_workflow else {}),
                "prompt": f"Execute {name} task {i}",
                "expected_output": "Valid output",
                "assertions": ["Follows workflow"],
            }
            for i in range(3)
        ]
        (sdir / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": name, "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )
    return sdir


class TestRunEvals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.alpha = _create_skill(self.root, "alpha-skill")
        self.other = _create_skill(self.root, "other-skill", with_evals=False, with_workflow=False)

    def test_schema_mode_passes_valid_skill(self):
        res = run_evals.validate_eval_schema(self.alpha)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["evals_count"], 3)
        self.assertEqual(res["positive_triggers"], 5)
        self.assertEqual(res["negative_triggers"], 5)

    def test_schema_mode_fails_missing_eval_file_ref(self):
        data = json.loads((self.alpha / "evals" / "evals.json").read_text(encoding="utf-8"))
        data["evals"][0]["files"] = ["references/nonexistent.md"]
        (self.alpha / "evals" / "evals.json").write_text(json.dumps(data), encoding="utf-8")
        res = run_evals.validate_eval_schema(self.alpha)
        self.assertFalse(res["ok"])
        self.assertTrue(any("missing path" in e for e in res["errors"]))

    def test_schema_mode_rejects_traversal_and_non_object_json(self):
        (self.alpha / "evals" / "evals.json").write_text("[1, 2, 3]", encoding="utf-8")
        res_non_obj = run_evals.validate_eval_schema(self.alpha)
        self.assertFalse(res_non_obj["ok"])
        self.assertTrue(res_non_obj["errors"])

        triggers = [
            {"query": f"run alpha-skill case {i}", "should_trigger": True, "expected_workflow": "workflows/main.md"}
            for i in range(5)
        ] + [
            {"query": f"unrelated other task {i}", "should_trigger": False, "expected_skill": "other-skill"}
            for i in range(5)
        ]
        for bad_path in ("../other-skill/SKILL.md", "/etc/passwd", "", "."):
            evals = [
                {
                    "id": i,
                    "name": f"case-{i}",
                    "workflow": "workflows/main.md",
                    "prompt": f"Execute alpha-skill task {i}",
                    "expected_output": "Valid output",
                    "files": [bad_path] if i == 0 else [],
                    "assertions": ["Follows workflow"],
                }
                for i in range(3)
            ]
            (self.alpha / "evals" / "evals.json").write_text(
                json.dumps({"skill_name": "alpha-skill", "triggers": triggers, "evals": evals}),
                encoding="utf-8",
            )
            res = run_evals.validate_eval_schema(self.alpha)
            self.assertFalse(res["ok"], bad_path)
            self.assertTrue(any("invalid or missing path" in e for e in res["errors"]), res)

    def test_aggregate_grade_dir_handles_non_object_json_and_prints_gaps(self):
        gdir = self.root / "iteration-bad"
        vdir = gdir / "eval-0-case-0" / "with_skill"
        vdir.mkdir(parents=True)
        (vdir / "grading.json").write_text("[]", encoding="utf-8")
        bench = run_evals.aggregate_grade_dir(gdir, "alpha-skill")
        self.assertFalse(bench["ok"])
        self.assertTrue(any("root must be a JSON object" in g for g in bench["gaps"]), bench)

        (vdir / "grading.json").write_text(
            json.dumps({
                "run_id": "eval-0-with_skill",
                "expectations": [{"text": "ok", "passed": True, "evidence": "ok"}],
            }),
            encoding="utf-8",
        )
        (vdir / "timing.json").write_text('"not-an-object"', encoding="utf-8")
        import io
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = run_evals.main(["--mode", "tasks", "--grade-dir", str(gdir), str(self.alpha)])
        self.assertEqual(rc, 1)
        out = buf.getvalue()
        self.assertIn("FAIL", out)
        self.assertIn("gap:", out)
        self.assertIn("timing.json", out)

    def test_triggers_dry_run_loads_all_catalog_skills(self):
        res = run_evals.run_trigger_eval(self.alpha, self.root, runner="dry-run")
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["catalog_size"], 2)
        self.assertEqual(res["total_queries"], 10)
        self.assertIn("other-skill", res["prompts"][0]["prompt"])

    def test_triggers_runner_scoring(self):
        replies = ["alpha-skill"] * 5 + ["other-skill"] * 5
        with mock.patch.object(run_evals, "_run_cli_judge", side_effect=replies):
            res = run_evals.run_trigger_eval(self.alpha, self.root, runner="agy")
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["metrics"]["recall"], 1.0)
        self.assertEqual(res["metrics"]["false_positive_rate"], 0.0)

    def test_parse_selected_skills_avoids_hyphenated_compound_false_positives(self):
        self.assertEqual(
            run_evals.parse_selected_skills("Use my-alpha-skill-tool for this", {"alpha-skill"}),
            [],
        )
        self.assertEqual(
            run_evals.parse_selected_skills("Load alpha-skill for this.", {"alpha-skill"}),
            ["alpha-skill"],
        )

    def test_tasks_manifest_and_aggregation(self):
        manifests = run_evals.build_task_manifests(self.alpha)
        self.assertTrue(manifests["ok"])
        self.assertEqual(manifests["eval_count"], 3)

        gdir = self.root / "iteration-1"
        for variant, passed in (("with_skill", True), ("without_skill", False)):
            vdir = gdir / "eval-0-case-0" / variant
            vdir.mkdir(parents=True)
            (vdir / "grading.json").write_text(
                json.dumps({
                    "run_id": f"eval-0-{variant}",
                    "expectations": [{"text": "Follows workflow", "passed": passed, "evidence": "ok"}],
                }),
                encoding="utf-8",
            )
            (vdir / "timing.json").write_text(json.dumps({"total_tokens": 500, "duration_ms": 1500}))

        bench = run_evals.aggregate_grade_dir(gdir, "alpha-skill")
        self.assertTrue(bench["ok"], bench)
        self.assertEqual(bench["delta_pass_rate"], 1.0)

    def test_self_test_exits_zero(self):
        self.assertEqual(run_evals.main(["--self-test"]), 0)


if __name__ == "__main__":
    unittest.main()
