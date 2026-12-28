# LLM Wiki Plugin

Antigravity plugin bundling the `llm-wiki` skill and specialist `llm-wiki` agent for operating a Git-backed Obsidian Markdown knowledge store (`${KNOWLEDGE_DIR:-$HOME/knowledge}`).

## Included Components
- **Skills (all user-invokable):**
  - `skills/llm-wiki/` — core schema, invariants, vault discovery, and router
  - `skills/wiki-ingest/` — Layer 1 `raw/` placement (`clippings/`, `manuals/`, `assets/`) and Layer 2 compilation
  - `skills/wiki-search/` — index-first search & Q&A with exact `[[note-id]]` citations
  - `skills/wiki-lint/` — self-contained 4-actor lint/audit loop from `graph-health.md`
  - `skills/wiki-remember/` — remember specific facts/decisions/preferences or wrap up session takeaways as `trust: candidate` entries
- **Agent:** `agents/llm-wiki.md` — specialist agent backed by all 5 skills for both main-agent and delegated subagent use.

## Vault Safety
All hard invariants remain enforced inside the vault itself via tracked Git hooks (`.githooks/pre-commit`), `uv run scripts/*.py`, and `gitleaks`—no client-specific hooks or background timers are required.

## Deployment
Managed in dotfiles under `dot_gemini/config/plugins/llm-wiki/`. Run `chezmoi apply` (with explicit confirmation) to install into `~/.gemini/config/plugins/llm-wiki/`.
