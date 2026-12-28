"""Structural regression tests for plugin agents, prompts, and chezmoi symlinks."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGINS_DIR = REPO_ROOT / "dot_gemini" / "config" / "plugins"
PROMPTS_DIR = REPO_ROOT / ".github" / "prompts"
COMMANDS_JSON_PATH = REPO_ROOT / ".chezmoidata" / "commands.json"
AI_AUTHORING_SCRIPTS = PLUGINS_DIR / "prompt-assistant" / "skills" / "ai-authoring" / "scripts"
CHEZMOI_AVAILABLE = shutil.which("chezmoi") is not None

DELETED_AGENTS = (
    "ai-specialist",
    "code-reviewer",
    "epic-orchestrator",
    "git-specialist",
    "project-architect",
    "software-engineer",
    "terse-pro",
    "web-researcher",
)


class TestAgentAndPromptAlignment(unittest.TestCase):
    """Verify active plugin agents, prompts without deleted agent refs, and chezmoi symlinks."""

    def test_prompts_have_no_deleted_agent_references(self) -> None:
        self.assertFalse((REPO_ROOT / ".github" / "agents").exists(), "Deleted .github/agents directory should not exist")
        self.assertFalse(
            (PROMPTS_DIR / "project-lifecycle.prompt.md").exists(),
            "Obsolete project-lifecycle.prompt.md should not exist",
        )
        self.assertFalse(
            (PROMPTS_DIR / "code-review.prompt.md").exists(),
            "Legacy code-review.prompt.md should not exist (replaced by .github/skills/code-review/)",
        )

        if str(AI_AUTHORING_SCRIPTS) not in sys.path:
            sys.path.insert(0, str(AI_AUTHORING_SCRIPTS))
        import validate_commands

        prompt_files = sorted(PROMPTS_DIR.glob("*.prompt.md"))
        self.assertGreater(len(prompt_files), 0, "Expected at least one prompt file")

        for prompt_file in prompt_files:
            meta, _body = validate_commands.split_command_file(prompt_file)
            self.assertNotIn(
                meta.get("agent"),
                DELETED_AGENTS,
                f"Deleted agent binding in {prompt_file.name}: {meta.get('agent')}",
            )
            text = prompt_file.read_text(encoding="utf-8")
            for agent in DELETED_AGENTS:
                self.assertNotIn(
                    f"{agent}.agent.md",
                    text,
                    f"Deleted agent filename referenced in {prompt_file.name}: {agent}.agent.md",
                )

        commit_text = (PROMPTS_DIR / "commit.prompt.md").read_text(encoding="utf-8")
        self.assertIn("git-expert", commit_text, "Missing 'git-expert' in commit.prompt.md")
        self.assertNotIn("git-specialist", commit_text, "Deleted agent 'git-specialist' referenced in commit.prompt.md")

    def test_agent_and_command_validators_pass(self) -> None:
        plugin_agents = sorted(PLUGINS_DIR.glob("*/agents/*.md"))
        self.assertGreater(len(plugin_agents), 0, "Expected at least one plugin agent definition")
        agent_args = [str(p) for p in plugin_agents]

        for validator, args in (
            ("validate_agents.py", agent_args),
            ("validate_antigravity.py", agent_args),
            ("validate_commands.py", [str(PROMPTS_DIR)]),
        ):
            res = subprocess.run(
                ["python3", str(AI_AUTHORING_SCRIPTS / validator), *args],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                res.returncode,
                0,
                f"{validator} failed on {args}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
            )
            if validator == "validate_antigravity.py":
                self.assertNotIn(
                    " : WARN",
                    res.stdout,
                    f"{validator} emitted warnings on {args}:\nSTDOUT:\n{res.stdout}",
                )

    def test_commands_json_includes_validate_and_master_merge(self) -> None:
        data = json.loads(COMMANDS_JSON_PATH.read_text(encoding="utf-8"))
        allow = data["commands"]["allow"]
        self.assertIn("./validate.sh", allow)
        self.assertIn("git merge origin/master", allow)

    def test_chezmoi_symlink_templates_resolve_to_existing_targets(self) -> None:
        self.assertFalse((REPO_ROOT / "dot_agents" / "symlink_agents.tmpl").exists())
        self.assertFalse((REPO_ROOT / "dot_gemini" / "config" / "symlink_agents.tmpl").exists())

        chezmoiremove = REPO_ROOT / ".chezmoiremove"
        self.assertTrue(chezmoiremove.is_file(), f"Missing {chezmoiremove}")
        removed_entries = {line.strip() for line in chezmoiremove.read_text(encoding="utf-8").splitlines() if line.strip()}
        for stale_link in (".agents/agents", ".gemini/config/agents"):
            self.assertIn(stale_link, removed_entries, f"Missing '{stale_link}' in .chezmoiremove")
        for managed_by_skills_cli in (".agents/skills", ".gemini/config/skills"):
            self.assertNotIn(
                managed_by_skills_cli,
                removed_entries,
                f"'{managed_by_skills_cli}' must not be in .chezmoiremove (would wipe skills CLI installs)",
            )

        for removed_tmpl in ("dot_agents/symlink_skills.tmpl", "dot_gemini/config/symlink_skills.tmpl"):
            self.assertFalse(
                (REPO_ROOT / removed_tmpl).exists(),
                f"{removed_tmpl} should be removed (skills are installed via skills CLI)",
            )

        expected_templates = {
            "dot_agents/symlink_rules.tmpl": ".github/instructions/",
            "dot_agents/symlink_workflows.tmpl": ".github/prompts/",
            "dot_gemini/config/symlink_global_workflows.tmpl": ".github/prompts/",
            "dot_gemini/config/symlink_rules.tmpl": ".github/instructions/",
        }
        for rel, target_rel in expected_templates.items():
            tmpl_path = REPO_ROOT / rel
            expected_tmpl = f"{{{{ .chezmoi.sourceDir }}}}/{target_rel}"
            self.assertTrue(tmpl_path.is_file(), f"Missing {tmpl_path}")
            self.assertEqual(tmpl_path.read_text(encoding="utf-8"), expected_tmpl)
            target_dir = REPO_ROOT / target_rel.rstrip("/")
            self.assertTrue(target_dir.is_dir(), f"Missing symlink target directory: {target_dir}")
            if CHEZMOI_AVAILABLE:
                out = subprocess.check_output(
                    [
                        "chezmoi",
                        "--source",
                        str(REPO_ROOT),
                        "--persistent-state",
                        "/tmp/chezmoitest.boltdb",
                        "execute-template",
                        expected_tmpl,
                    ],
                    cwd=REPO_ROOT,
                    text=True,
                )
                self.assertEqual(out, f"{REPO_ROOT}/{target_rel}")
                self.assertTrue(os.path.isdir(out.rstrip("/")))


if __name__ == "__main__":
    unittest.main()
