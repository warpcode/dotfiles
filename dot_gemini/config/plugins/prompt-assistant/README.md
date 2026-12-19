# prompt-assistant

Antigravity plugin providing an isolated `prompt-assistant` agent and bundled prompt-engineering skills.

## Contents

- `plugin.json` — Plugin manifest and starter prompts.
- `agents/prompt-assistant.md` — Custom agent configured with:
  - `mainAgent: true` and `subagent: true`
  - `model: pro`
  - `commandExecutionPolicy: sandbox`
  - `excludeDefaultComponents: true`
  - `inheritMcp: false` and `inheritCustomizations: false` (no inherited MCP servers or external customizations)
  - Explicit `tools` allowlist and relative `skills` reference to `../skills/prompt-engineering`
- `skills/prompt-engineering/SKILL.md` — Bundled prompt design, audit, and tightening workflow.

## Adding More Plugin Skills

1. Create `skills/<skill-name>/SKILL.md` inside this plugin directory with standard `name` and `description` YAML frontmatter.
2. Add `../skills/<skill-name>` to the `skills:` list in `agents/prompt-assistant.md`.
3. Sync changes to `~/.gemini/config/plugins/prompt-assistant` with:
   ```bash
   chezmoi apply ~/.gemini/config/plugins/prompt-assistant
   ```
