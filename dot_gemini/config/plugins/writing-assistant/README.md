# writing-assistant

Antigravity plugin providing an isolated `writing-assistant` agent and bundled skills for natural prose, structured summarisation, and document authoring and auditing.

## Contents

- `plugin.json` — Plugin manifest and starter prompts.
- `agents/writing-assistant.md` — Custom agent configured with:
  - `mainAgent: true` and `subagent: true`
  - `model: pro`
  - `commandExecutionPolicy: sandbox`
  - `excludeDefaultComponents: true`
  - `inheritMcp: false` and `inheritCustomizations: false` (no inherited MCP servers or external customizations)
  - Explicit `tools` allowlist and relative `skills` references to `../skills/natural-writing`, `../skills/summariser`, and `../skills/document-authoring`
- `skills/natural-writing/SKILL.md` — Prose drafting, revision, and AI-tell audit rules with `scripts/scan_tells.py`.
- `skills/summariser/SKILL.md` — Strict five-mode summarisation (`executive`, `action`, `technical`, `incident`, `distill`).
- `skills/document-authoring/SKILL.md` — Drafting and auditing guidance for emails, difficult correspondence, formal letters, formal statements, memos, proposals, and reports.

## Adding More Plugin Skills

1. Create `skills/<skill-name>/SKILL.md` inside this plugin directory with standard `name` and `description` YAML frontmatter.
2. Add `../skills/<skill-name>` to the `skills:` list in `agents/writing-assistant.md`.
3. Sync changes to `~/.gemini/config/plugins/writing-assistant` with:
   ```bash
   chezmoi apply ~/.gemini/config/plugins/writing-assistant
   ```
