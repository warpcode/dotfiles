"""Structural regression tests for standalone utility and domain skills (#408)."""

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".github" / "skills"
WRITING_PLUGIN_DIR = REPO_ROOT / "dot_gemini" / "config" / "plugins" / "writing-assistant"
WRITING_SKILLS_DIR = WRITING_PLUGIN_DIR / "skills"
PM_PLUGIN_DIR = REPO_ROOT / "dot_gemini" / "config" / "plugins" / "project-management"
PM_SKILL_DIR = PM_PLUGIN_DIR / "skills" / "pm-delivery"
DEV_PLUGIN_DIR = REPO_ROOT / "dot_gemini" / "config" / "plugins" / "software-development"
DEV_SKILLS_DIR = DEV_PLUGIN_DIR / "skills"


class TestDomainSkills(unittest.TestCase):
    """Verify issue #408 acceptance criteria across utility and domain skills."""

    def test_adhd_advisor_single_routing_and_no_loops_or_security_block(self) -> None:
        skill_md = (SKILLS_DIR / "adhd-advisor" / "SKILL.md").read_text(encoding="utf-8")
        for forbidden in (
            "Wait(",
            "SECURITY FRAMEWORK",
            "Threat Model",
            "command injection",
            "LOADING STRATEGY",
            "ROUTING LOGIC",
        ):
            self.assertNotIn(forbidden, skill_md, f"Unexpected '{forbidden}' in adhd-advisor/SKILL.md")

        for ref in (
            "adhd-task-strategies.md",
            "adhd-technical-task-breakdowns.md",
            "adhd-real-world-task-breakdowns.md",
        ):
            self.assertEqual(
                len(re.findall(re.escape(ref), skill_md)),
                1,
                f"Expected exactly one routing reference to {ref} in adhd-advisor/SKILL.md",
            )

    def test_document_authoring_extracted_templates_and_no_interview_scripts(self) -> None:
        skill_dir = WRITING_SKILLS_DIR / "document-authoring"
        skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        for forbidden in (
            "How to ask",
            "Never pepper with multiple questions",
            "Just so I can tailor this well",
            "Example wrap-up:",
        ):
            self.assertNotIn(forbidden, skill_md, f"Conversational script '{forbidden}' left in document-authoring/SKILL.md")

        tone_ref = skill_dir / "references" / "tone-and-templates.md"
        self.assertTrue(tone_ref.is_file(), f"Missing {tone_ref}")
        tone_text = tone_ref.read_text(encoding="utf-8").lower()
        for expected in ("tone calibration", "de-escalat", "structural templates"):
            self.assertIn(expected, tone_text)

        self.assertNotIn("## Tone Calibration Summary", skill_md)
        for ref in (
            "tone-and-templates.md",
            "difficult-emails.md",
            "formal-letters.md",
            "formal-statements.md",
            "business-documents.md",
            "writing-and-auditing-rubric.md",
        ):
            self.assertTrue((skill_dir / "references" / ref).is_file(), f"Missing {ref}")
            self.assertIn(ref, skill_md)

    def test_secrets_vault_classifier_extracted_custom_attributes(self) -> None:
        skill_dir = SKILLS_DIR / "secrets-vault-classifier"
        skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        attr_ref = skill_dir / "references" / "custom-attributes-automation.md"
        self.assertTrue(attr_ref.is_file(), f"Missing {attr_ref}")

        attr_text = attr_ref.read_text(encoding="utf-8")
        for field in ("SSH_Host", "llm_provider", "env:<VAR_NAME>", "Algorithm"):
            self.assertIn(field, attr_text)

        taxonomy_ref = skill_dir / "references" / "taxonomy-and-rules.md"
        self.assertTrue(taxonomy_ref.is_file(), f"Missing {taxonomy_ref}")
        taxonomy_text = taxonomy_ref.read_text(encoding="utf-8")
        self.assertIn("## 1. Tag Namespaces", taxonomy_text)
        self.assertIn("## 2. Compatibility Matrix", taxonomy_text)

        for ref in (
            "custom-attributes-automation.md",
            "taxonomy-and-rules.md",
            "templates-catalog.md",
            "cloakenv-blueprints.md",
        ):
            self.assertIn(ref, skill_md)
        self.assertNotIn("## Custom Attribute Schemas", skill_md)

    def test_html_to_markdown_extracted_obsidian_clippings(self) -> None:
        skill_dir = SKILLS_DIR / "html-to-markdown"
        skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        obs_ref = skill_dir / "references" / "obsidian-clippings.md"
        self.assertTrue(obs_ref.is_file(), f"Missing {obs_ref}")

        obs_text = obs_ref.read_text(encoding="utf-8")
        for token in ("==text==", "clippings", "title:", "source:", "author:"):
            self.assertIn(token, obs_text)

        for ref in ("element-mapping.md", "defuddle-options.md", "obsidian-clippings.md"):
            self.assertIn(ref, skill_md)
        self.assertNotIn("## Obsidian-Specific Extensions", skill_md)

    def test_healthy_baseline_skills_intact(self) -> None:
        for skill_name in ("google-antigravity-cli", "youtube"):
            skill_md = SKILLS_DIR / skill_name / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
            text = skill_md.read_text(encoding="utf-8")
            self.assertNotIn("Wait(", text)
            self.assertNotIn("SECURITY FRAMEWORK", text)

        natural_writing_md = WRITING_SKILLS_DIR / "natural-writing" / "SKILL.md"
        self.assertTrue(natural_writing_md.is_file(), f"Missing {natural_writing_md}")
        nw_text = natural_writing_md.read_text(encoding="utf-8")
        self.assertNotIn("Wait(", nw_text)
        self.assertNotIn("SECURITY FRAMEWORK", nw_text)

        shell_scripting_md = DEV_SKILLS_DIR / "shell-scripting" / "SKILL.md"
        self.assertTrue(shell_scripting_md.is_file(), f"Missing {shell_scripting_md}")
        ss_text = shell_scripting_md.read_text(encoding="utf-8")
        self.assertNotIn("Wait(", ss_text)
        self.assertNotIn("SECURITY FRAMEWORK", ss_text)

    def test_writing_assistant_plugin_structure(self) -> None:
        import json

        manifest_path = WRITING_PLUGIN_DIR / "plugin.json"
        self.assertTrue(manifest_path.is_file(), f"Missing {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("name"), "writing-assistant")
        self.assertTrue(manifest.get("description"))
        self.assertEqual(len(manifest.get("suggestedPrompts", [])), 3)

        agent_path = WRITING_PLUGIN_DIR / "agents" / "writing-assistant.md"
        self.assertTrue(agent_path.is_file(), f"Missing {agent_path}")
        agent_text = agent_path.read_text(encoding="utf-8")
        for expected in (
            "mainAgent: true",
            "subagent: true",
            "model: pro",
            "commandExecutionPolicy: sandbox",
            "excludeDefaultComponents: true",
            "inheritMcp: false",
            "inheritCustomizations: false",
            "../skills/natural-writing",
            "../skills/summariser",
            "../skills/document-authoring",
        ):
            self.assertIn(expected, agent_text, f"Missing '{expected}' in writing-assistant.md")

        for skill_name in ("natural-writing", "summariser", "document-authoring"):
            skill_dir = WRITING_SKILLS_DIR / skill_name
            self.assertTrue((skill_dir / "SKILL.md").is_file(), f"Missing SKILL.md for {skill_name}")
            self.assertTrue((skill_dir / "evals" / "evals.json").is_file(), f"Missing evals.json for {skill_name}")

        summariser_text = (WRITING_SKILLS_DIR / "summariser" / "SKILL.md").read_text(encoding="utf-8")
        for mode in ("executive", "action", "technical", "incident", "distill"):
            self.assertIn(mode, summariser_text, f"Missing mode '{mode}' in summariser/SKILL.md")

        self.assertFalse((SKILLS_DIR / "natural-writing").exists(), "Legacy .github/skills/natural-writing should be moved")
        self.assertFalse((SKILLS_DIR / "email-authoring").exists(), "Legacy .github/skills/email-authoring should be moved")

    def test_project_management_plugin_structure(self) -> None:
        import json
        import sys

        manifest_path = PM_PLUGIN_DIR / "plugin.json"
        self.assertTrue(manifest_path.is_file(), f"Missing {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("name"), "project-management")
        self.assertTrue(manifest.get("description"))
        self.assertEqual(len(manifest.get("suggestedPrompts", [])), 3)

        # Avoid global skill-name collision with .github/skills/project-management
        self.assertFalse((PM_PLUGIN_DIR / "skills" / "project-management").exists())
        self.assertTrue((SKILLS_DIR / "project-management" / "SKILL.md").is_file())

        agent_path = PM_PLUGIN_DIR / "agents" / "project-management.md"
        self.assertTrue(agent_path.is_file(), f"Missing {agent_path}")
        agent_text = agent_path.read_text(encoding="utf-8")
        for expected in (
            "mainAgent: true",
            "subagent: true",
            "model: pro",
            "commandExecutionPolicy: sandbox",
            "excludeDefaultComponents: true",
            "inheritMcp: false",
            "inheritCustomizations: false",
            "../skills/pm-delivery",
        ):
            self.assertIn(expected, agent_text, f"Missing '{expected}' in project-management.md")

        scripts_dir = str(REPO_ROOT / "dot_gemini" / "config" / "plugins" / "prompt-assistant" / "skills" / "ai-authoring" / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import validate_agents
        import validate_antigravity

        for validator_name, mod in (
            ("validate_agents", validate_agents),
            ("validate_antigravity", validate_antigravity),
        ):
            results = mod.validate_agent(agent_path)
            bad = [(c, s, d) for c, s, d in results if s in ("FAIL", "WARN")]
            self.assertEqual(bad, [], f"{validator_name} reported issues: {bad}")

        skill_md_path = PM_SKILL_DIR / "SKILL.md"
        self.assertTrue(skill_md_path.is_file(), f"Missing {skill_md_path}")
        skill_text = skill_md_path.read_text(encoding="utf-8")
        self.assertIn("name: pm-delivery", skill_text)
        self.assertIn("disable-slash-command: true", skill_text)

        for linked in (
            "@workflows/write-ticket.md",
            "@workflows/audit-tickets.md",
            "@workflows/decompose-and-validate.md",
            "@workflows/choose-workflow.md",
            "@workflows/reconcile-progress.md",
            "@references/ticket-writing.md",
            "@references/ticket-auditing.md",
            "@references/workflow-methodologies.md",
            "@references/tracking-and-reporting.md",
            "@templates/ticket.md",
            "@templates/ticket-audit.md",
            "@templates/progress-report.md",
            "@scripts/validate_dag.py",
        ):
            self.assertIn(linked, skill_text, f"Missing 1-hop link '{linked}' in pm-delivery/SKILL.md")

        ticket_tpl = (PM_SKILL_DIR / "templates" / "ticket.md").read_text(encoding="utf-8")
        self.assertIn("## Intended Outcome", ticket_tpl)
        self.assertIn("Explicitly out of scope", ticket_tpl)
        self.assertNotIn("DT-xxx", ticket_tpl)
        self.assertNotIn("Plan: <slug>", ticket_tpl)

        audit_tpl = (PM_SKILL_DIR / "templates" / "ticket-audit.md").read_text(encoding="utf-8")
        self.assertIn("| Severity | Ticket / Field | Defect | Impact | Evidence | Exact Fix |", audit_tpl)
        self.assertIn("Definition of Done", audit_tpl)

        report_tpl = (PM_SKILL_DIR / "templates" / "progress-report.md").read_text(encoding="utf-8")
        self.assertNotIn("(SPEC.md)", report_tpl)
        self.assertNotIn("- [x] **No ", report_tpl)
        for code in ("PREMATURE_CLOSURE", "PHANTOM_COMPLETION", "VISIBLE", "PARTIAL", "NOT_VISIBLE", "EXTERNAL"):
            self.assertIn(code, report_tpl, f"Missing '{code}' in progress-report.md")

        evals_path = PM_SKILL_DIR / "evals" / "evals.json"
        evals_data = json.loads(evals_path.read_text(encoding="utf-8"))
        self.assertEqual(evals_data.get("skill_name"), "pm-delivery")
        for case in evals_data.get("evals", []):
            for rel_file in case.get("files", []):
                self.assertTrue((PM_SKILL_DIR / rel_file).is_file(), f"Missing eval fixture: {rel_file}")

    def test_software_development_plugin_structure(self) -> None:
        import json
        import sys

        manifest_path = DEV_PLUGIN_DIR / "plugin.json"
        self.assertTrue(manifest_path.is_file(), f"Missing {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("name"), "software-development")
        self.assertTrue(manifest.get("description"))
        self.assertEqual(len(manifest.get("suggestedPrompts", [])), 3)

        bundled_skills = (
            "code-engineering",
            "code-security-audit",
            "code-infra-docker",
            "git-expert",
            "github",
            "changelog",
            "shell-scripting",
        )

        agent_path = DEV_PLUGIN_DIR / "agents" / "software-development.md"
        self.assertTrue(agent_path.is_file(), f"Missing {agent_path}")
        agent_text = agent_path.read_text(encoding="utf-8")
        for expected in (
            "mainAgent: true",
            "subagent: true",
            "model: pro",
            "commandExecutionPolicy: sandbox",
            "excludeDefaultComponents: true",
            "inheritMcp: false",
            "inheritCustomizations: false",
            *(f"../skills/{name}" for name in bundled_skills),
        ):
            self.assertIn(expected, agent_text, f"Missing '{expected}' in software-development.md")

        scripts_dir = str(REPO_ROOT / "dot_gemini" / "config" / "plugins" / "prompt-assistant" / "skills" / "ai-authoring" / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import validate_agents
        import validate_antigravity

        for validator_name, mod in (
            ("validate_agents", validate_agents),
            ("validate_antigravity", validate_antigravity),
        ):
            results = mod.validate_agent(agent_path)
            bad = [(c, s, d) for c, s, d in results if s in ("FAIL", "WARN")]
            self.assertEqual(bad, [], f"{validator_name} reported issues: {bad}")

        for skill_name in bundled_skills:
            skill_md = DEV_SKILLS_DIR / skill_name / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md for {skill_name}")
            self.assertIn("disable-slash-command: true", skill_md.read_text(encoding="utf-8"))
            self.assertFalse((SKILLS_DIR / skill_name).exists(), f"Legacy .github/skills/{skill_name} should be moved")


if __name__ == "__main__":
    unittest.main()
