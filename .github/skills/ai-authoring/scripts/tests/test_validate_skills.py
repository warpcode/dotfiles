import json
import unittest
import os
import sys
import tempfile
from pathlib import Path

# Add the script directory to sys.path so we can import the script
SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPT_DIR)

import validate

class TestSplitSkillMd(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.skill_md_path = Path(self.temp_dir.name) / "SKILL.md"

    def test_valid_split(self):
        content = """---
name: my-skill
description: Does something
---
# Body
This is the body.
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        meta, body_lines = validate.split_skill_md(self.skill_md_path)

        self.assertEqual(meta, {
            "name": "my-skill",
            "description": "Does something",
        })
        self.assertEqual(body_lines, ["# Body", "This is the body."])

    def test_invalid_yaml_frontmatter(self):
        content = """---
invalid yaml line without colon
---
# Body
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        with self.assertRaises(ValueError):
            validate.split_skill_md(self.skill_md_path)

    def test_valid_yaml_plain_scalars_and_comments(self):
        content = """---
description: Don't do this # comment
url: https://example.com#section
color: "#ff0000"
issue: "#147"
platform: Target [x86_64] platform
metadata: {"a": 1} # note
name: "x" # he said "hi"
comment_only: # this is a comment
---
# Body
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        meta, body_lines = validate.split_skill_md(self.skill_md_path)
        self.assertEqual(meta["description"], "Don't do this")
        self.assertEqual(meta["url"], "https://example.com#section")
        self.assertEqual(meta["color"], "#ff0000")
        self.assertEqual(meta["issue"], "#147")
        self.assertEqual(meta["platform"], "Target [x86_64] platform")
        self.assertIn(meta["metadata"], ['{"a": 1}', {'a': 1}])
        self.assertEqual(meta["name"], "x")
        self.assertIn(meta["comment_only"], ["", None])

    def test_invalid_yaml_nested_or_overclosed_collections(self):
        for invalid_input in [
            "metadata: [a, [b, c]",
            "metadata: {a: b}}",
            'name: "quoted" (important)',
            "name:\taudit-target-skill",
            "description: >not-a-block-scalar",
        ]:
            content = f"---\n{invalid_input}\n---\n# Body"
            self.skill_md_path.write_text(content, encoding="utf-8")
            with self.assertRaises(ValueError, msg=f"Expected ValueError for {invalid_input!r}"):
                validate.split_skill_md(self.skill_md_path)

    def test_standard_markdown_without_frontmatter(self):
        content = """# Header
This is a standard markdown document without any frontmatter.
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        with self.assertRaises(ValueError) as context:
            validate.split_skill_md(self.skill_md_path)
        self.assertIn("missing '---' frontmatter opener on line 1", str(context.exception))

    def test_horizontal_rule_in_body(self):
        content = """---
name: my-skill
description: Does something
---
# Section 1
---
# Section 2
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        meta, body_lines = validate.split_skill_md(self.skill_md_path)
        self.assertEqual(meta, {"name": "my-skill", "description": "Does something"})
        self.assertEqual(body_lines, ["# Section 1", "---", "# Section 2"])

    def test_empty_frontmatter(self):
        content = """---
---
# Body
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        meta, body_lines = validate.split_skill_md(self.skill_md_path)
        self.assertEqual(meta, {})
        self.assertEqual(body_lines, ["# Body"])

    def test_missing_frontmatter_opener(self):
        content = """name: my-skill
description: Does something
---
# Body
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        with self.assertRaises(ValueError) as context:
            validate.split_skill_md(self.skill_md_path)
        self.assertIn("missing '---' frontmatter opener on line 1", str(context.exception))

    def test_empty_file(self):
        self.skill_md_path.write_text("", encoding="utf-8")
        with self.assertRaises(ValueError) as context:
            validate.split_skill_md(self.skill_md_path)
        self.assertIn("missing '---' frontmatter opener on line 1", str(context.exception))

    def test_missing_frontmatter_closer(self):
        content = """---
name: my-skill
description: Does something
# Body
"""
        self.skill_md_path.write_text(content, encoding="utf-8")
        with self.assertRaises(ValueError) as context:
            validate.split_skill_md(self.skill_md_path)
        self.assertIn("frontmatter not closed with '---'", str(context.exception))


class TestScriptsCompile(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.skill_dir = Path(self.temp_dir.name) / "test-skill"
        self.skill_dir.mkdir()
        (self.skill_dir / "SKILL.md").write_text(
            "---\n"
            "name: test-skill\n"
            "description: >\n"
            "  Test skill. Use when testing script compilation.\n"
            "---\n"
            "# Body\n"
        )
        self.scripts_dir = self.skill_dir / "scripts"
        self.scripts_dir.mkdir()

    def test_invalid_python_syntax(self):
        bad_py = self.scripts_dir / "broken.py"
        bad_py.write_text("def invalid_syntax(\n")

        results = validate.validate_skill(self.skill_dir)
        compile_fails = [detail for check, status, detail in results if check == "scripts-compile" and status == "FAIL"]
        self.assertEqual(len(compile_fails), 1)
        detail = compile_fails[0]
        self.assertIn("scripts/broken.py", detail)
        self.assertNotIn("\n", detail)

    def test_dangling_python_symlink(self):
        dangling_py = self.scripts_dir / "dangling.py"
        try:
            dangling_py.symlink_to(self.scripts_dir / "nonexistent.py")
        except OSError:
            self.skipTest("Symlinks not supported in this environment")

        results = validate.validate_skill(self.skill_dir)
        compile_fails = [detail for check, status, detail in results if check == "scripts-compile" and status == "FAIL"]
        self.assertEqual(len(compile_fails), 1)
        detail = compile_fails[0]
        self.assertIn("scripts/dangling.py", detail)
        self.assertNotIn("\n", detail)


class TestScriptability(unittest.TestCase):
    """The workflow-scriptability WARN: narration-only workflows must be
    detected, and prohibitions/English prose must not be."""

    def findings(self, *lines):
        return validate._scriptability_findings(list(lines))

    def test_clean_skill_has_no_findings(self):
        self.assertEqual(self.findings(
            "Run `scripts/bundle.sh --repo O/R --pr 42` to gather everything.",
            "Then compare the CI conclusions with the review decision.",
        ), [])

    def test_detects_shell_loop(self):
        found = self.findings("for f in $(git diff --name-only); do")
        self.assertTrue(any("shell loop" in f for f in found), found)

    def test_loop_detected_on_the_keyword_line(self):
        # Matching is line-oriented, so a multi-line loop is reported on the
        # line carrying the keyword. The body alone is indistinguishable from an
        # ordinary pipeline, so it is not flagged.
        found = self.findings(
            "for f in $(git diff --name-only); do",
            "  git show origin/main:$f | jq .path",
        )
        self.assertEqual(len([f for f in found if "shell loop" in f]), 1)

    def test_detects_inline_python(self):
        found = self.findings('Run python3 -c "import json; print(json.load(f))"')
        self.assertTrue(any("inline python3 -c" in f for f in found), found)

    def test_detects_chained_pipe_filter(self):
        found = self.findings("git log --oneline | grep fix | jq -r .sha")
        self.assertTrue(any("chained pipe filter" in f for f in found), found)

    def test_detects_command_chain(self):
        found = self.findings(
            "1. Run gh pr view 42 --json title",
            "2. Run gh pr checks 42",
        )
        self.assertTrue(any("documented instruction lines" in f for f in found),
                        found)

    def test_single_command_line_is_not_a_chain(self):
        self.assertEqual(self.findings("1. Run gh pr view 42 --json title"), [])

    def test_prohibition_is_not_flagged(self):
        self.assertEqual(self.findings(
            "Never write an inline python3 -c script.",
            "Do not use a shell loop here.",
        ), [])

    def test_passing_mention_is_not_flagged(self):
        self.assertEqual(self.findings(
            "Flag any use of `python3 -c \"...\"` as an audit finding.",
            "There is no gh in the local clone; the runner has no API access.",
        ), [])

    def test_english_for_is_not_a_loop(self):
        self.assertEqual(self.findings(
            "Collect the data for the report and summarise it.",
            "Iterate for each open pull request.",
        ), [])

    def test_fenced_code_is_ignored(self):
        text = validate.strip_fenced_blocks([
            "Never do this:",
            "```bash",
            "for f in a b; do gh pr view $f; done",
            "```",
            "Use the bundle instead.",
        ])
        self.assertEqual(validate._scriptability_findings(text), [])

    def test_nested_four_backtick_fenced_code_is_ignored(self):
        text = validate.strip_fenced_blocks([
            "Example:",
            "````markdown",
            "```bash",
            "bash scripts/example-only.sh",
            "```",
            "````",
            "After fence.",
        ])
        self.assertEqual(text, ["Example:", "After fence."])

    def test_warn_does_not_fail_the_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "loopy-skill"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: loopy-skill\n"
                "description: >\n"
                "  Loops inline. Use when the user asks for a loop.\n"
                "---\n"
                "# Loopy\n"
                "for f in $(git diff --name-only); do\n"
                "  git show origin/main:$f\n"
                "done\n"
            )
            results = validate.validate_skill(skill)
            statuses = {c: s for c, s, _ in results}
            self.assertEqual(statuses["workflow-scriptability"], "WARN")
            self.assertFalse(any(s == "FAIL" for _, s, _ in results))


class TestKnowledgeCentreRoutingHub(unittest.TestCase):
    """Routing-hub Knowledge Centre skills pass validation cleanly."""

    def _write_minimal_evals(self, skill_dir, name):
        (skill_dir / "evals").mkdir(exist_ok=True)
        triggers = [{"query": f"use {name} {i}", "should_trigger": True} for i in range(5)]
        triggers += [{"query": f"unrelated {i}", "should_trigger": False} for i in range(5)]
        evals = [
            {
                "id": i,
                "name": f"case-{i}",
                "prompt": f"Run {name} {i}",
                "expected_output": "Output",
                "assertions": ["Meets spec"],
            }
            for i in range(3)
        ]
        (skill_dir / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": name, "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )

    def test_pure_knowledge_centre_hub_passes_without_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "domain-knowledge"
            (skill / "references").mkdir(parents=True)
            (skill / "templates").mkdir()
            (skill / "references" / "core-rules.md").write_text("# Core Rules\n")
            (skill / "templates" / "report.md").write_text("# Report\n")
            sibling = Path(tmp) / "other-skill" / "references"
            sibling.mkdir(parents=True)
            (sibling / "artifact-decision-matrix.md").write_text("# Matrix\n")
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: domain-knowledge\n"
                "description: >\n"
                "  Domain knowledge centre for sample architecture. Use when\n"
                "  reviewing or designing sample modules.\n"
                "---\n"
                "# Domain Knowledge Centre\n\n"
                "| Need | Resource |\n"
                "|---|---|\n"
                "| Core rules | `@references/core-rules.md` |\n"
                "| Report schema | `templates/report.md` |\n"
                "| Artifact placement | `../other-skill/references/artifact-decision-matrix.md` |\n"
            )
            self._write_minimal_evals(skill, "domain-knowledge")
            results = validate.validate_skill(skill)
            statuses = {c: s for c, s, _ in results}
            self.assertFalse(any(s in ("FAIL", "WARN") for _, s, _ in results), results)
            self.assertEqual(statuses["resources-exist"], "PASS")
            self.assertEqual(statuses["workflow-scriptability"], "PASS")

    def test_missing_cross_skill_resource_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "domain-knowledge"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: domain-knowledge\n"
                "description: >\n"
                "  Domain knowledge centre for sample architecture. Use when\n"
                "  reviewing or designing sample modules.\n"
                "---\n"
                "# Domain Knowledge Centre\n\n"
                "| Need | Resource |\n"
                "|---|---|\n"
                "| Missing sibling | `../other-skill/references/missing.md` |\n"
            )
            results = validate.validate_skill(skill)
            self.assertIn(
                ("resources-exist", "FAIL", "missing: ../other-skill/references/missing.md"),
                results,
            )

    def test_missing_resource_in_reference_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "domain-knowledge"
            (skill / "references").mkdir(parents=True)
            (skill / "references" / "guide.md").write_text(
                "See `@references/missing.md` for details.\n"
            )
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: domain-knowledge\n"
                "description: >\n"
                "  Domain knowledge centre. Use when checking guide links.\n"
                "---\n"
                "# Domain Knowledge\n\n"
                "See `@references/guide.md`.\n"
            )
            results = validate.validate_skill(skill)
            self.assertIn(
                ("resources-exist", "FAIL", "missing: references/guide.md: references/missing.md"),
                results,
            )

    def test_missing_resource_in_template_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "domain-knowledge"
            (skill / "templates").mkdir(parents=True)
            (skill / "templates" / "sample.md").write_text(
                "Use `templates/missing.md`.\n"
            )
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: domain-knowledge\n"
                "description: >\n"
                "  Domain knowledge centre. Use when checking template links.\n"
                "---\n"
                "# Domain Knowledge\n\n"
                "See `templates/sample.md`.\n"
            )
            results = validate.validate_skill(skill)
            self.assertIn(
                ("resources-exist", "FAIL", "missing: templates/sample.md: templates/missing.md"),
                results,
            )

    def test_tool_backed_routing_hub_passes_without_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "tool-hub"
            (skill / "references").mkdir(parents=True)
            (skill / "scripts").mkdir()
            (skill / "references" / "api-gotchas.md").write_text("# Gotchas\n")
            (skill / "scripts" / "gather.py").write_text("print('ok')\n")
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: tool-hub\n"
                "description: >\n"
                "  Tool knowledge centre. Use when inspecting tool state.\n"
                "---\n"
                "# Tool Hub\n\n"
                "| Need | Resource |\n"
                "|---|---|\n"
                "| API gotchas | `@references/api-gotchas.md` |\n"
                "| Snapshot gather | `@scripts/gather.py` |\n"
            )
            self._write_minimal_evals(skill, "tool-hub")
            results = validate.validate_skill(skill)
            statuses = {c: s for c, s, _ in results}
            self.assertFalse(any(s in ("FAIL", "WARN") for _, s, _ in results), results)
            self.assertEqual(statuses["orphan-scripts"], "PASS")
            self.assertEqual(statuses["scripts-compile"], "PASS")


class TestWorkflowsAndEvals(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.skill = Path(self.temp_dir.name) / "wf-eval-skill"
        (self.skill / "workflows").mkdir(parents=True)
        (self.skill / "references").mkdir(parents=True)
        (self.skill / "references" / "rules.md").write_text("# Rules\n", encoding="utf-8")
        (self.skill / "workflows" / "review.md").write_text(
            "# Review\nRead `@references/rules.md`.\n", encoding="utf-8"
        )
        (self.skill / "SKILL.md").write_text(
            "---\n"
            "name: wf-eval-skill\n"
            "description: >\n"
            "  Workflow skill. Use when running workflow eval tests.\n"
            "---\n"
            "# WF Skill\n"
            "Follow `@workflows/review.md` and `@references/rules.md`.\n",
            encoding="utf-8",
        )

    def test_workflows_without_evals_fails(self):
        results = dict((c, s) for c, s, _ in validate.validate_skill(self.skill))
        self.assertEqual(results["evals-valid"], "FAIL")

    def test_workflow_missing_from_triggers_fails(self):
        (self.skill / "evals").mkdir()
        triggers = [{"query": f"q{i}", "should_trigger": True} for i in range(5)]
        triggers += [{"query": f"n{i}", "should_trigger": False} for i in range(5)]
        evals = [
            {
                "id": i,
                "name": f"c{i}",
                "workflow": "workflows/review.md",
                "prompt": "do",
                "expected_output": "done",
                "assertions": ["ok"],
            }
            for i in range(3)
        ]
        (self.skill / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )
        statuses = {c: s for c, s, _ in validate.validate_skill(self.skill, strict_evals=True)}
        self.assertEqual(statuses["evals-valid"], "FAIL")

    def test_valid_workflows_and_evals_passes_strict(self):
        (self.skill / "evals").mkdir()
        triggers = [
            {"query": f"q{i}", "should_trigger": True, "expected_workflow": "workflows/review.md"}
            for i in range(5)
        ]
        triggers += [{"query": f"n{i}", "should_trigger": False} for i in range(5)]
        evals = [
            {
                "id": i,
                "name": f"c{i}",
                "workflow": "workflows/review.md",
                "prompt": "do",
                "expected_output": "done",
                "assertions": ["ok"],
            }
            for i in range(3)
        ]
        (self.skill / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )
        statuses = {c: s for c, s, _ in validate.validate_skill(self.skill, strict_evals=True)}
        self.assertEqual(statuses["resources-exist"], "PASS")
        self.assertEqual(statuses["evals-valid"], "PASS")

    def test_nested_workflows_require_eval_and_trigger_coverage(self):
        sub_wf = self.skill / "workflows" / "sub" / "step.md"
        sub_wf.parent.mkdir(parents=True)
        sub_wf.write_text("# Sub step\n", encoding="utf-8")
        (self.skill / "SKILL.md").write_text(
            "---\n"
            "name: wf-eval-skill\n"
            "description: >\n"
            "  Workflow skill. Use when running workflow eval tests.\n"
            "---\n"
            "# WF Skill\n"
            "Follow `@workflows/review.md`, `@workflows/sub/step.md`, and `@references/rules.md`.\n",
            encoding="utf-8",
        )
        (self.skill / "evals").mkdir()
        triggers = [
            {"query": f"q{i}", "should_trigger": True, "expected_workflow": "workflows/review.md"}
            for i in range(5)
        ] + [{"query": f"n{i}", "should_trigger": False} for i in range(5)]
        evals = [
            {
                "id": i,
                "name": f"c{i}",
                "workflow": "workflows/review.md",
                "prompt": "do",
                "expected_output": "done",
                "assertions": ["ok"],
            }
            for i in range(3)
        ]
        (self.skill / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )
        results = dict((c, (s, d)) for c, s, d in validate.validate_skill(self.skill, strict_evals=True))
        self.assertEqual(results["evals-valid"][0], "FAIL")
        self.assertIn("workflows/sub/step.md", results["evals-valid"][1])

        triggers[0]["expected_workflow"] = "workflows/sub/step.md"
        evals[0]["workflow"] = "workflows/sub/step.md"
        (self.skill / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )
        statuses = {c: s for c, s, _ in validate.validate_skill(self.skill, strict_evals=True)}
        self.assertEqual(statuses["evals-valid"], "PASS")

    def test_rejects_non_canonical_or_traversal_workflow_paths(self):
        (self.skill / "evals").mkdir()
        for bad_wf in ("SKILL.md", "./workflows/review.md", "../README.md", "/etc/passwd"):
            triggers = [
                {"query": f"q{i}", "should_trigger": True, "expected_workflow": bad_wf if i == 0 else "workflows/review.md"}
                for i in range(5)
            ] + [{"query": f"n{i}", "should_trigger": False} for i in range(5)]
            evals = [
                {
                    "id": i,
                    "name": f"c{i}",
                    "workflow": bad_wf if i == 0 else "workflows/review.md",
                    "prompt": "do",
                    "expected_output": "done",
                    "assertions": ["ok"],
                }
                for i in range(3)
            ]
            (self.skill / "evals" / "evals.json").write_text(
                json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
                encoding="utf-8",
            )
            statuses = {c: s for c, s, _ in validate.validate_skill(self.skill, strict_evals=True)}
            self.assertEqual(statuses["evals-valid"], "FAIL", bad_wf)

    def test_skip_tests_flag_skips_scripts_tests(self):
        (self.skill / "scripts" / "tests").mkdir(parents=True)
        (self.skill / "scripts" / "tests" / "test_fail.py").write_text(
            "import unittest\nclass F(unittest.TestCase):\n    def test_x(self): self.fail('boom')\n",
            encoding="utf-8",
        )
        (self.skill / "evals").mkdir()
        triggers = [
            {"query": f"q{i}", "should_trigger": True, "expected_workflow": "workflows/review.md"}
            for i in range(5)
        ] + [{"query": f"n{i}", "should_trigger": False} for i in range(5)]
        evals = [
            {
                "id": i,
                "name": f"c{i}",
                "workflow": "workflows/review.md",
                "prompt": "do",
                "expected_output": "done",
                "assertions": ["ok"],
            }
            for i in range(3)
        ]
        (self.skill / "evals" / "evals.json").write_text(
            json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
            encoding="utf-8",
        )
        res_skip = dict((c, s) for c, s, _ in validate.validate_skill(self.skill, strict_evals=True, skip_tests=True))
        self.assertEqual(res_skip["scripts-compile"], "PASS")
        res_run = dict((c, s) for c, s, _ in validate.validate_skill(self.skill, strict_evals=True, skip_tests=False))
        self.assertEqual(res_run["scripts-compile"], "FAIL")

    def test_rejects_unsafe_boolean_or_duplicate_eval_ids(self):
        (self.skill / "evals").mkdir()
        triggers = [
            {"query": f"q{i}", "should_trigger": True, "expected_workflow": "workflows/review.md"}
            for i in range(5)
        ] + [{"query": f"n{i}", "should_trigger": False} for i in range(5)]
        for bad_ids in (
            [True, 1, 2],
            ["../escape", "1", "2"],
            ["a/b", "1", "2"],
            ["bad id", "1", "2"],
            ["dup", "dup", "3"],
        ):
            evals = [
                {
                    "id": bad_ids[i],
                    "name": f"c{i}",
                    "workflow": "workflows/review.md",
                    "prompt": "do",
                    "expected_output": "done",
                    "assertions": ["ok"],
                }
                for i in range(3)
            ]
            (self.skill / "evals" / "evals.json").write_text(
                json.dumps({"skill_name": "wf-eval-skill", "triggers": triggers, "evals": evals}),
                encoding="utf-8",
            )
            statuses = {c: s for c, s, _ in validate.validate_skill(self.skill, strict_evals=True)}
            self.assertEqual(statuses["evals-valid"], "FAIL", bad_ids)


if __name__ == "__main__":
    unittest.main()
