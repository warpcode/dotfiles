# warpcode/dotfiles

Chezmoi-managed dotfiles. Edit sources in `dot_*` — never touch stowed files in `$HOME`.

## Skills — load BEFORE starting work
Browse standalone skills in `.github/skills/` and plugin-bundled skills in `dot_gemini/config/plugins/*/skills/`, and load the matching `SKILL.md` before executing. Do this first, not
after improvising: a review audited by hand costs an order of magnitude more tool calls than one
driven by a skill's bundled script.

| Task | Skill |
|---|---|
| Auditing or reviewing any PR | `code-review` (`.github/skills/code-review/`), `code-engineering` + `github` (`dot_gemini/config/plugins/software-development/skills/`) |
| Git/PR workflow, branch hygiene, conflict triage | `git-expert` (`dot_gemini/config/plugins/software-development/skills/git-expert/`) |
| Security findings, exposure, auth review | `code-security-audit` (`dot_gemini/config/plugins/software-development/skills/code-security-audit/`) |
| GitHub operations (PRs, issues, Sub-Issues, Dependabot, `gh` CLI) | `github` (`dot_gemini/config/plugins/software-development/skills/github/`) |
| Project planning, ADRs, ticket DAGs, and progress tracking | `project-management` (`.github/skills/project-management/`) |
| Jira queries, issue assessment, and reports | `jira` (`.github/skills/jira/`) |
| Post-session skill/instruction improvement | `ai-conversation-review` (`.github/skills/ai-conversation-review/`) |

For isolated ticket authoring, epic decomposition, DAG validation, and delivery tracking, use the `project-management` plugin agent (`dot_gemini/config/plugins/project-management/agents/project-management.md`). Other isolated plugin agents live under `dot_gemini/config/plugins/*/agents/`.

Prefer a loaded skill's bundled script over a hand-rolled command chain — if the skill ships a
script for a step, run it rather than writing an equivalent loop.

## Loads
- `.github/copilot-instructions.md` — Ponytail mode (auto).
- `.github/instructions/*.md` — auto-applied via `applyTo` (go, mise, zsh).
- `dot_agents/AGENTS.md` — guardrails + technical invariants.

## Validation
Run `./validate.sh` from the repo root before declaring any change verified — never hand-assemble
the individual checks. It mirrors CI (`lint.yml`, `python-tests.yml`, `test.yml`): `zsh -n`,
`py_compile`, zsh suites (`dot_zsh/tests/*.zsh` in `lint.yml`; `*.test.zsh` across matrix
containers in `test.yml`), and `unittest` discovery under `.github/skills/*/scripts`,
`dot_gemini/config/plugins/*/skills/*/scripts`, and `tests/` (skipping pre-existing master
failures `test_ai_guard` and `test_software_hooks` — never use that list to hide a new failure).
Locally, `./validate.sh` also executes `bash -n`, `stray-artifacts`, `shellcheck` (which has no
CI workflow), and `skill-packages` (`validate.py --skip-tests` across `.github/skills/*` and
`dot_gemini/config/plugins/*/skills/*`). `--fast` skips Python `unittest` and `skill-packages`
(still runs syntax, `stray-artifacts`, Zsh tests, `shellcheck`, and `py_compile`), `--lint-only`
runs syntax, `stray-artifacts`, `shellcheck`, and `py_compile` only, `--changed` scopes checks to
files changed vs `origin/master` (plus untracked files), and `--json` emits a machine-readable
summary.

## Architecture Invariants
- **Secrets Management**: Scripts and tools MUST remain blind to the secret provider (such as `cloakenv`); rely on standard environment variables (`GITHUB_TOKEN` / `GH_TOKEN`) or native tool configs. Secret resolution is handled via `df.config` (`resolve`/`hydrate`) and `df.keychain`/`df.keepass` (sources in `dot_local/bin/executable_df.*`).
- **Profile Configuration Hierarchy**: Base configuration is loaded first, layered with profile overrides discovered by `df.fs profile list` (`dot_local/bin/executable_df.fs`) via `jq` recursive merge.
- **Service Logging**: macOS `launchd` agents use shell redirection (`>`) in `ProgramArguments` for log truncation on each run; Linux `systemd` services delegate to `journald` via `StandardOutput=journal`.

## Destructive gates (explicit approval required)
- `chezmoi apply` / `mise bootstrap --only packages`
- `rm -rf` near a symlink (`readlink`/`ls -l` first)
- `git push --force`, PR merge, network-impacting changes
- See `dot_agents/AGENTS.md` §3 for the full gate.

Approval scope: approval covers **only the actions explicitly enumerated** in the request that
sought it. Direct confirmation ("confirmed", "proceed", "go ahead") in response to an enumerated
pre-flight list authorises that exact list; it does not carry forward to the next gate or to a
newly discovered action.

`~/.gemini/config/skills/` (and `~/.agents/skills/`) is a direct symlink to `.github/skills/` in this repository; edit standalone skills directly under `.github/skills/`. Plugin-bundled skills live under `dot_gemini/config/plugins/<plugin>/skills/` (deployed to `~/.gemini/config/plugins/<plugin>/skills/`) — always edit their sources under `dot_gemini/config/plugins/`.
