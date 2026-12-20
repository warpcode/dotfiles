# software-development

Antigravity plugin providing an isolated `software-development` agent and bundled skills covering the full software development lifecycle: architecture, implementation, TDD, code review, security audits, Docker/Compose, shell scripting, Git, GitHub, and changelog/release management.

## Contents

- `plugin.json` — Plugin manifest and starter prompts.
- `agents/software-development.md` — Custom agent configured with:
  - `mainAgent: true` and `subagent: true`
  - `model: pro`
  - `commandExecutionPolicy: sandbox`
  - `excludeDefaultComponents: true`
  - `inheritMcp: false` and `inheritCustomizations: false` (no MCP servers or external customizations, not even inherited)
  - Explicit `tools` allowlist and relative `skills` references to all 7 bundled skills
- `skills/` — Bundled knowledge centres (all set `disable-slash-command: true`):
  - `code-engineering` — Architecture, SOLID/GoF, DB/ORM/migrations, TDD, performance, and code review.
  - `code-security-audit` — SAST, OWASP Top 10, configuration hardening, and TCP bind verification.
  - `code-infra-docker` — Dockerfile hardening, multi-stage builds, Compose topologies, and volumes.
  - `git-expert` — Branching strategies, Conventional Commits, worktrees, conflict triage, and recovery.
  - `github` — PR workflows, review threads/anchors, issues, Dependabot, and releases (via bundled scripts and `gh` CLI; no MCP).
  - `changelog` — Keep a Changelog 1.1.0, SemVer 2.0.0, `changelog-provenance`, and release auditing.
  - `shell-scripting` — Bash and Zsh conventions, Google Shell Style Guide, and dotfiles standards.

## Syncing with Chezmoi

Sync changes to `~/.gemini/config/plugins/software-development` with:

```bash
chezmoi apply ~/.gemini/config/plugins/software-development
```

## Future Roadmap

- Break down the bundled knowledge centres into focused core features.
- Evaluate executable skills and workflows to expose selectively as invocable slash commands.
