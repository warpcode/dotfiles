"""Structural regression tests for refactored project-* and jira-* skills."""

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".github" / "skills"


class TestProjectJiraSkills(unittest.TestCase):
    """Verify issue #405 acceptance criteria across project-* and jira-* skills."""

    def test_project_tickets_hierarchy_and_dag_reference(self) -> None:
        pm_dir = SKILLS_DIR / "project-management"
        dag_ref = pm_dir / "references" / "tickets-and-dags.md"
        self.assertTrue(dag_ref.is_file(), f"Missing {dag_ref}")
        content = dag_ref.read_text(encoding="utf-8").lower()
        for phrase in ("ready frontier", "cycle", "depends on", "blocked by", "stack"):
            self.assertIn(phrase, content, f"Missing '{phrase}' in {dag_ref}")

        skill_md = (pm_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("tickets-and-dags.md", skill_md)
        self.assertTrue((pm_dir / "scripts" / "validate_dag.py").is_file())
        self.assertTrue((pm_dir / "evals" / "evals.json").is_file())

    def test_project_tracker_no_literal_subagent_schemas_and_3way_reconciliation(self) -> None:
        for legacy in ("project-adr", "project-planner", "project-tickets", "project-tracker"):
            self.assertFalse((SKILLS_DIR / legacy).exists(), f"Legacy project skill still exists: {legacy}")

        pm_dir = SKILLS_DIR / "project-management"
        for md_file in pm_dir.rglob("*.md"):
            text = md_file.read_text(encoding="utf-8")
            self.assertNotIn("invoke_subagent", text, f"Found invoke_subagent in {md_file}")
            self.assertNotIn('"TypeName"', text, f'Found "TypeName" in {md_file}')

        skill_md = (pm_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(skill_md, r"Branch\s*/\s*PR")
        reconcile_wf = (pm_dir / "workflows" / "reconcile-progress.md").read_text(encoding="utf-8").lower()
        tracking_ref = (pm_dir / "references" / "tracking-and-evidence.md").read_text(encoding="utf-8").lower()
        self.assertIn("sequencing", reconcile_wf)
        self.assertIn("sequencing", tracking_ref)

    def test_shared_criterion_evidence_verification_reference(self) -> None:
        crit_ref = SKILLS_DIR / "project-management" / "references" / "criterion-evidence-verification.md"
        self.assertTrue(crit_ref.is_file(), f"Missing {crit_ref}")

        pm_skill = (SKILLS_DIR / "project-management" / "SKILL.md").read_text(encoding="utf-8")
        jira_assess_wf = (SKILLS_DIR / "jira" / "workflows" / "issue-assessment.md").read_text(encoding="utf-8")
        self.assertIn("criterion-evidence-verification.md", pm_skill)
        self.assertIn("1:1 criterion matrix", jira_assess_wf.lower())

    def test_project_planner_and_adr_are_declarative(self) -> None:
        forbidden = ("socratic", "grill", "ask_question", "invoke_subagent")
        skill_text = (SKILLS_DIR / "project-management" / "SKILL.md").read_text(encoding="utf-8").lower()
        for token in forbidden:
            self.assertNotIn(token, skill_text, f"Found '{token}' in project-management/SKILL.md")

    def test_jira_skills_consolidated_without_rigid_prompt(self) -> None:
        for legacy in ("jira-api", "jira-issue-assessment", "jira-reporting"):
            self.assertFalse((SKILLS_DIR / legacy).exists(), f"Legacy jira skill still exists: {legacy}")

        jira_dir = SKILLS_DIR / "jira"
        for expected in (
            jira_dir / "SKILL.md",
            jira_dir / "workflows" / "issue-assessment.md",
            jira_dir / "workflows" / "generate-report.md",
            jira_dir / "evals" / "evals.json",
        ):
            self.assertTrue(expected.is_file(), f"Missing consolidated jira file: {expected}")

        skill_text = (jira_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("exactly: do not omit", skill_text.lower())

    def test_ticket_templates_make_plan_trailer_optional(self) -> None:
        templates_dir = SKILLS_DIR / "project-management" / "templates"
        self.assertTrue((templates_dir / "adr.md").is_file())
        for name in ("task.md", "story.md"):
            text = (templates_dir / name).read_text(encoding="utf-8")
            self.assertNotIn("| **Plan Link** |", text, f"Mandatory Plan Link in {name}")
            self.assertIn("Traceability (Optional)", text, f"Missing optional Traceability in {name}")
        task_text = (templates_dir / "task.md").read_text(encoding="utf-8")
        self.assertIn("Parent Story / Epic (Optional)", task_text)
        self.assertNotIn("| **Parent Story / Epic** |", task_text)
        parent_line = next(line for line in task_text.splitlines() if "Parent Story / Epic (Optional)" in line)
        self.assertNotIn("docs/plans adapter only", parent_line)
        trace_line = next(line for line in task_text.splitlines() if "Traceability (Optional)" in line)
        self.assertIn("`Closes #...` (issue-first)", trace_line)
        self.assertIn("`Plan: <slug>:<TSK-xxx>` (docs/plans adapter only)", trace_line)


if __name__ == "__main__":
    unittest.main()
