"""Structural regression tests for the invocable code-review skill."""

from pathlib import Path
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / ".github" / "skills" / "code-review"
LEGACY_PROMPT = REPO_ROOT / ".github" / "prompts" / "code-review.prompt.md"
AI_SCRIPTS_DIR = (
    REPO_ROOT
    / "dot_gemini"
    / "config"
    / "plugins"
    / "prompt-assistant"
    / "skills"
    / "ai-authoring"
    / "scripts"
)

if str(AI_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(AI_SCRIPTS_DIR))

import validate as validate_mod  # noqa: E402


class TestCodeReviewSkill(unittest.TestCase):
    """Verify structure, invocability, coverage matrix, and scripts of code-review skill."""

    def test_skill_passes_strict_validator_and_eval_schema(self) -> None:
        results = validate_mod.validate_skill(SKILL_DIR, skip_tests=False, strict_evals=True)
        bad = [(name, status, detail) for name, status, detail in results if status in ("FAIL", "WARN")]
        self.assertEqual(bad, [], f"validate_skill reported issues: {bad}")

        schema = subprocess.run(
            [sys.executable, str(AI_SCRIPTS_DIR / "evals.py"), "--mode", "schema", str(SKILL_DIR)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(schema.returncode, 0, f"evals schema failed: {schema.stdout}\n{schema.stderr}")

    def test_skill_is_invocable_and_has_one_hop_links(self) -> None:
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: code-review", skill_md)
        self.assertIn("user-invocable: true", skill_md)
        self.assertNotIn("disable-slash-command: true", skill_md)
        self.assertLess(len(skill_md.splitlines()), 120, "SKILL.md routing hub should stay under 120 lines")

        for linked in (
            "@workflows/full-coverage-review.md",
            "@workflows/pr-review-submission.md",
            "@references/coverage-matrix.md",
            "@references/severity-and-disposition.md",
            "@references/review-modes.md",
            "@templates/full-review-report.md",
            "@scripts/review_snapshot.py",
            "@scripts/check_coverage_ledger.py",
        ):
            self.assertIn(linked, skill_md, f"Missing 1-hop link '{linked}' in SKILL.md")

    def test_all_twelve_domains_present_in_matrix_and_template(self) -> None:
        matrix = (SKILL_DIR / "references" / "coverage-matrix.md").read_text(encoding="utf-8")
        template = (SKILL_DIR / "templates" / "full-review-report.md").read_text(encoding="utf-8")
        for i in range(1, 13):
            dom = f"D{i}"
            self.assertIn(dom, matrix, f"Missing {dom} in coverage-matrix.md")
            self.assertIn(f"| {dom} |", template, f"Missing {dom} row in full-review-report.md")

    def test_legacy_prompt_removed(self) -> None:
        self.assertFalse(LEGACY_PROMPT.exists(), f"Legacy colliding prompt still exists: {LEGACY_PROMPT}")

    def test_bundled_scripts_self_test_and_sample_report(self) -> None:
        snap = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "review_snapshot.py"), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(snap.returncode, 0, snap.stderr)

        ledger = subprocess.run(
            [sys.executable, str(SKILL_DIR / "scripts" / "check_coverage_ledger.py"), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ledger.returncode, 0, ledger.stderr)

        sample = subprocess.run(
            [
                sys.executable,
                str(SKILL_DIR / "scripts" / "check_coverage_ledger.py"),
                "--input",
                str(SKILL_DIR / "evals" / "fixtures" / "sample-review-report.md"),
                "--strict",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(sample.returncode, 0, f"Sample report failed strict check: {sample.stdout}\n{sample.stderr}")


if __name__ == "__main__":
    unittest.main()
