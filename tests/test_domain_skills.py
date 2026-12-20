"""Structural regression tests for standalone utility and domain skills (#408)."""

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".github" / "skills"
WRITING_PLUGIN_DIR = REPO_ROOT / "dot_gemini" / "config" / "plugins" / "writing-assistant"
WRITING_SKILLS_DIR = WRITING_PLUGIN_DIR / "skills"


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
        for skill_name in ("shell-scripting", "google-antigravity-cli", "youtube"):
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


if __name__ == "__main__":
    unittest.main()
