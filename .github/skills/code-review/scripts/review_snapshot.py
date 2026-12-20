#!/usr/bin/env python3
"""Deterministic Phase 1 code-review snapshot & pre-diff integrity gatherer.

Pure Python stdlib. Report-only (never modifies the working tree or git refs).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

ALWAYS_DOMAINS = ["D1", "D3", "D4", "D6", "D10", "D12"]

DOMAIN_ORDER = [f"D{i}" for i in range(1, 13)]

TAG_TO_DOMAINS: dict[str, list[str]] = {
    "concurrency": ["D2"],
    "security-sensitive": ["D3"],
    "auth": ["D3"],
    "config-secrets": ["D3", "D7"],
    "code": ["D6", "D7"],
    "db-migration": ["D5", "D6"],
    "infra-docker": ["D7", "D8"],
    "ci-workflow": ["D7", "D8"],
    "shell-script": ["D8", "D10"],
    "frontend-ui": ["D6", "D9"],
    "dependencies-lockfile": ["D11"],
    "api-contract": ["D4"],
}

ESCALATION_TAGS = {
    "security-sensitive",
    "auth",
    "db-migration",
    "infra-docker",
    "ci-workflow",
    "api-contract",
    "config-secrets",
    "dependencies-lockfile",
}

DIFF_HEADER_RE = re.compile(r"^diff --git a/(.*?) b/(.*?)$")
HUNK_HEADER_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
CONFLICT_MARKER_RE = re.compile(r"^(<{7}(\s|$)|={7}$|>{7}(\s|$))")
ARTIFACT_PATTERNS: list[tuple[str, re.Pattern[str], bool]] = [
    # (kind, regex, skip_tests_and_docs)
    ("conflict_marker", CONFLICT_MARKER_RE, False),
    ("private_key", PRIVATE_KEY_RE, False),
    ("console_log", re.compile(r"\bconsole\.log\("), True),
    ("debugger", re.compile(r"\bdebugger\s*;?"), True),
    ("python_breakpoint", re.compile(r"\bbreakpoint\(\s*\)|\bpdb\.set_trace\(\s*\)"), True),
    ("shell_xtrace", re.compile(r"(?:^|[;&|]\s*)set\s+-[a-zA-Z]*x"), True),
    ("wip_hack_marker", re.compile(r"\b(HACK|WIP|XXX)\b"), True),
]

CONTENT_TAG_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "concurrency",
        re.compile(
            r"\b(async\s+def|await\b|asyncio\.|threading\.|multiprocessing\.|mutex|Mutex|sync\.Mutex|rwlock|goroutine|go\s+func|Promise\.all|worker_threads|semaphore|lock\s*\()",
            re.IGNORECASE,
        ),
    ),
    (
        "auth",
        re.compile(
            r"\b(jwt|oauth|oidc|bearer|rbac|acl|authenticate|authorize|authorization|session_token|password_hash|bcrypt|argon2|login|logout|csrf|permission)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "security-sensitive",
        re.compile(
            r"\b(subprocess\.|os\.system|eval\(|exec\(|pickle\.loads|yaml\.load\(|innerHTML|dangerouslySetInnerHTML|SELECT\s+.+\s+FROM|INSERT\s+INTO|UPDATE\s+.+\s+SET|DELETE\s+FROM|crypto\.|hmac\.|tls|ssl|cors|ssrf|0\.0\.0\.0)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "db-migration",
        re.compile(
            r"\b(ALTER\s+TABLE|CREATE\s+INDEX|DROP\s+TABLE|DROP\s+COLUMN|ON\s+DELETE\s+CASCADE|ADD\s+COLUMN|op\.add_column|op\.create_table|op\.drop_column|CREATE\s+TABLE)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "api-contract",
        re.compile(
            r"\b(openapi|swagger|@app\.route|@router\.|app\.(?:get|post|put|patch|delete)\(|graphql|protobuf|gRPC)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "config-secrets",
        re.compile(
            r"\b(API_KEY|SECRET_KEY|ACCESS_TOKEN|PRIVATE_KEY|GITHUB_TOKEN|AWS_SECRET|DATABASE_URL|PASSWORD)\b"
        ),
    ),
]

TEST_EXTENSIONS = (".test.js", ".spec.js", ".test.ts", ".spec.ts", ".test.tsx", ".spec.tsx", ".test.zsh")
DOC_EXTENSIONS = (".md", ".rst", ".txt", ".adoc")
CODE_EXTENSIONS = (
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".rb",
    ".php",
    ".c",
    ".h",
    ".cc",
    ".cpp",
    ".cs",
    ".swift",
    ".scala",
    ".lua",
    ".sql",
)
SHELL_EXTENSIONS = (".sh", ".bash", ".zsh")
FRONTEND_EXTENSIONS = (".tsx", ".jsx", ".css", ".scss", ".sass", ".less", ".html", ".vue", ".svelte")
LOCKFILE_NAMES = {
    "package.json",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "pipfile",
    "pipfile.lock",
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "go.mod",
    "go.sum",
    "cargo.toml",
    "cargo.lock",
    "gemfile",
    "gemfile.lock",
    "composer.json",
    "composer.lock",
}


def run_git(repo_dir: Path, args: list[str], check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo_dir),
        text=True,
        capture_output=True,
        check=check,
    )


def parse_unified_diff(diff_text: str) -> list[dict[str, Any]]:
    """Parse unified git diff text into structured per-file records."""
    files: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    new_line_no = 0
    in_hunk = False

    for raw_line in diff_text.splitlines():
        m_diff = DIFF_HEADER_RE.match(raw_line)
        if m_diff:
            if current is not None:
                files.append(current)
            old_path, new_path = m_diff.group(1), m_diff.group(2)
            current = {
                "path": new_path if new_path != "/dev/null" else old_path,
                "old_path": old_path,
                "new_path": new_path,
                "status": "modified",
                "added": 0,
                "removed": 0,
                "binary": False,
                "added_lines": [],
            }
            new_line_no = 0
            in_hunk = False
            continue

        if current is None:
            continue

        if not in_hunk:
            if raw_line.startswith("new file mode"):
                current["status"] = "added"
                continue
            if raw_line.startswith("deleted file mode"):
                current["status"] = "deleted"
                continue
            if raw_line.startswith("rename from "):
                current["status"] = "renamed"
                current["old_path"] = raw_line[len("rename from "):].strip()
                continue
            if raw_line.startswith("rename to "):
                current["status"] = "renamed"
                new_p = raw_line[len("rename to "):].strip()
                current["new_path"] = new_p
                current["path"] = new_p
                continue
            if raw_line.startswith("Binary files ") or raw_line.startswith("GIT binary patch"):
                current["binary"] = True
                continue
            if raw_line.startswith("--- "):
                old_p = raw_line[4:].strip()
                if old_p == "/dev/null":
                    current["status"] = "added"
                elif old_p.startswith("a/"):
                    current["old_path"] = old_p[2:]
                continue
            if raw_line.startswith("+++ "):
                new_p = raw_line[4:].strip()
                if new_p == "/dev/null":
                    current["status"] = "deleted"
                    current["path"] = current["old_path"]
                elif new_p.startswith("b/"):
                    current["new_path"] = new_p[2:]
                    current["path"] = current["new_path"]
                continue

        m_hunk = HUNK_HEADER_RE.match(raw_line)
        if m_hunk:
            new_line_no = int(m_hunk.group(1))
            in_hunk = True
            continue

        if not in_hunk:
            continue

        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            current["added"] += 1
            current["added_lines"].append({"line": new_line_no, "text": raw_line[1:]})
            new_line_no += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            current["removed"] += 1
        elif raw_line.startswith(" "):
            new_line_no += 1
        elif raw_line.startswith("\\"):
            # "\ No newline at end of file"
            continue

    if current is not None:
        files.append(current)
    return files


def is_test_path(path: str) -> bool:
    low = path.lower()
    parts = Path(low).parts
    name = Path(low).name
    if any(seg in ("tests", "test", "__tests__", "spec", "evals", "fixtures") for seg in parts):
        return True
    if name.startswith("test_") or name.endswith("_test.py") or name.endswith("_test.go") or name.endswith("_test.rs"):
        return True
    return any(name.endswith(ext) for ext in TEST_EXTENSIONS)


def is_doc_path(path: str) -> bool:
    low = path.lower()
    name = Path(low).name
    if name.endswith(DOC_EXTENSIONS):
        return True
    return "/docs/" in f"/{low}"


def classify_file(entry: dict[str, Any]) -> list[str]:
    path = entry["path"]
    low = path.lower()
    name = Path(low).name
    parts = Path(low).parts
    tags: set[str] = set()

    is_test = is_test_path(path)
    is_doc = is_doc_path(path)
    if is_test:
        tags.add("tests")
    if is_doc:
        tags.add("docs")

    if name in LOCKFILE_NAMES or name.endswith((".lock", ".csproj")):
        tags.add("dependencies-lockfile")
    if name.startswith("dockerfile") or name.endswith(".dockerfile") or name in (
        "docker-compose.yml",
        "docker-compose.yaml",
        "compose.yml",
        "compose.yaml",
        ".dockerignore",
    ):
        tags.add("infra-docker")
    if ".github/workflows/" in low or low.startswith(".gitlab-ci") or name in ("jenkinsfile", "azure-pipelines.yml"):
        tags.add("ci-workflow")
    if name.endswith(SHELL_EXTENSIONS) or name.startswith("executable_"):
        tags.add("shell-script")
        tags.add("code")
    if name.endswith(FRONTEND_EXTENSIONS):
        tags.add("frontend-ui")
        if name.endswith((".tsx", ".jsx", ".vue", ".svelte")):
            tags.add("code")
    if name.endswith(CODE_EXTENSIONS):
        tags.add("code")

    if any(tok in low for tok in ("migration", "migrations/", "alembic/", "prisma/migrations", "flyway")) or name.endswith(".sql"):
        tags.add("db-migration")
    if any(tok in low for tok in ("openapi", "swagger", ".proto", ".graphql", ".gql")):
        tags.add("api-contract")
    if any(tok in low for tok in ("/auth/", "auth.", "oauth", "jwt", "rbac", "session", "login", "permission")):
        tags.add("auth")
    if any(tok in low for tok in (".env", "secret", "cloakenv", "keepass", "keychain", "credential", "tls", "cert", "security")):
        tags.add("config-secrets")
    if any(tok in low for tok in ("terraform", "helm/", "k8s/", "kubernetes", ".tf")):
        tags.add("infra-docker")

    # Content heuristics on added lines (avoid tagging pure docs as code risks)
    if not is_doc:
        added_blob = "\n".join(item["text"] for item in entry["added_lines"])
        for tag, pattern in CONTENT_TAG_PATTERNS:
            if pattern.search(added_blob):
                # Avoid flagging test fixtures for auth/security unless path also matches or secret pattern hits
                if is_test and tag in ("auth", "security-sensitive", "db-migration", "api-contract"):
                    continue
                tags.add(tag)

    # Ensure non-test, non-doc source files inside src/lib/pkg/bin/app get 'code' tag
    if not tags and any(seg in ("src", "lib", "pkg", "cmd", "app", "bin", "scripts") for seg in parts):
        tags.add("code")

    return sorted(tags)


def scan_artifacts(entry: dict[str, Any], tags: list[str]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    skip_noncritical = ("tests" in tags) or ("docs" in tags)
    for item in entry["added_lines"]:
        text = item["text"]
        for kind, pattern, only_prod in ARTIFACT_PATTERNS:
            if only_prod and skip_noncritical:
                continue
            if kind == "conflict_marker" and "docs" in tags and text.strip() == "=======":
                continue
            if pattern.search(text):
                snippet = text.strip()
                if kind == "private_key":
                    snippet = "[REDACTED_PRIVATE_KEY_HEADER]"
                elif len(snippet) > 120:
                    snippet = snippet[:117] + "..."
                hits.append(
                    {
                        "path": entry["path"],
                        "line": item["line"],
                        "kind": kind,
                        "snippet": snippet,
                    }
                )
    return hits


def compute_activated_domains(all_tags: set[str]) -> list[str]:
    domains = set(ALWAYS_DOMAINS)
    for tag in all_tags:
        for d in TAG_TO_DOMAINS.get(tag, ()):
            domains.add(d)
    return [d for d in DOMAIN_ORDER if d in domains]


def compute_mode_recommendation(
    requested_mode: str,
    all_tags: set[str],
    real_file_count: int,
    loc_added: int,
    loc_removed: int,
    test_only_diff: bool,
    emptied_or_shrunk: list[dict[str, Any]],
) -> tuple[str, list[str]]:
    reasons: list[str] = []
    for tag in sorted(ESCALATION_TAGS):
        if tag in all_tags:
            reasons.append(f"surface_tag:{tag}")
    if test_only_diff:
        reasons.append("test_only_diff")
    if emptied_or_shrunk:
        reasons.append("emptied_or_shrunk")
    if loc_added + loc_removed > 300:
        reasons.append(f"large_diff:{loc_added + loc_removed}_loc")
    if real_file_count > 10:
        reasons.append(f"wide_surface:{real_file_count}_files")

    if reasons:
        return "full", reasons
    return requested_mode, []


def git_blob_hash(repo_dir: Path, ref: str, path: str) -> str | None:
    res = run_git(repo_dir, ["rev-parse", "--verify", f"{ref}:{path}"])
    if res.returncode == 0:
        return res.stdout.strip()
    return None


def git_path_exists(repo_dir: Path, ref: str, path: str) -> bool:
    res = run_git(repo_dir, ["ls-tree", "--name-only", ref, "--", path])
    return res.returncode == 0 and bool(res.stdout.strip())


def git_file_line_count(repo_dir: Path, ref: str, path: str) -> int | None:
    res = run_git(repo_dir, ["show", f"{ref}:{path}"])
    if res.returncode != 0:
        return None
    if not res.stdout:
        return 0
    return len(res.stdout.splitlines())


def run_git_history_checks(
    repo_dir: Path,
    base_ref: str,
    head_ref: str,
    files: list[dict[str, Any]],
) -> tuple[dict[str, list[str]], list[dict[str, Any]], list[str]]:
    checks: dict[str, list[str]] = {
        "blob_identical_to_base": [],
        "same_path_exists_on_base": [],
        "self_reverting_paths": [],
    }
    emptied_from_git: list[dict[str, Any]] = []
    gaps: list[str] = []

    base_ok = run_git(repo_dir, ["rev-parse", "--verify", base_ref]).returncode == 0
    head_ok = run_git(repo_dir, ["rev-parse", "--verify", head_ref]).returncode == 0
    if not base_ok or not head_ok:
        missing = []
        if not base_ok:
            missing.append(base_ref)
        if not head_ok:
            missing.append(head_ref)
        gaps.append(f"Git ref(s) unavailable for history checks: {', '.join(missing)}")
        return checks, emptied_from_git, gaps

    log_res = run_git(repo_dir, ["log", "--name-only", "--pretty=format:", f"{base_ref}..{head_ref}"])
    touched_in_commits: set[str] = set()
    if log_res.returncode == 0:
        for line in log_res.stdout.splitlines():
            p = line.strip()
            if p:
                touched_in_commits.add(p)
    else:
        gaps.append(f"Unable to inspect commit log for {base_ref}..{head_ref}")

    seen_paths = {f["path"] for f in files}
    for entry in files:
        path = entry["path"]
        status = entry["status"]
        base_blob = git_blob_hash(repo_dir, base_ref, path)
        head_blob = git_blob_hash(repo_dir, head_ref, path)

        if base_blob is not None and head_blob is not None and base_blob == head_blob:
            checks["blob_identical_to_base"].append(path)
            if path in touched_in_commits:
                checks["self_reverting_paths"].append(path)

        if status == "added" and git_path_exists(repo_dir, base_ref, path):
            checks["same_path_exists_on_base"].append(path)

        if status == "modified" and not entry["binary"]:
            base_lines = git_file_line_count(repo_dir, base_ref, path)
            head_lines = git_file_line_count(repo_dir, head_ref, path)
            if base_lines is not None and head_lines is not None:
                if base_lines > 0 and head_lines == 0:
                    emptied_from_git.append(
                        {"path": path, "reason": "emptied", "base_lines": base_lines, "head_lines": head_lines}
                    )
                elif base_lines >= 10 and (base_lines - head_lines) >= 10 and head_lines <= base_lines * 0.2:
                    emptied_from_git.append(
                        {
                            "path": path,
                            "reason": "shrunk_ge_80pct",
                            "base_lines": base_lines,
                            "head_lines": head_lines,
                        }
                    )

    for path in sorted(touched_in_commits - seen_paths):
        base_blob = git_blob_hash(repo_dir, base_ref, path)
        head_blob = git_blob_hash(repo_dir, head_ref, path)
        if base_blob is not None and head_blob is not None and base_blob == head_blob:
            checks["self_reverting_paths"].append(path)

    for key in checks:
        checks[key] = sorted(set(checks[key]))
    return checks, emptied_from_git, gaps


def build_snapshot(
    diff_text: str,
    target_info: dict[str, Any],
    requested_mode: str,
    git_checks: dict[str, list[str]],
    emptied_from_git: list[dict[str, Any]],
    gaps: list[str],
) -> dict[str, Any]:
    raw_files = parse_unified_diff(diff_text)
    identical_set = set(git_checks.get("blob_identical_to_base", []))
    emptied_map = {item["path"]: item for item in emptied_from_git}

    files_out: list[dict[str, Any]] = []
    all_tags: set[str] = set()
    artifact_hits: list[dict[str, Any]] = []
    loc_added = 0
    loc_removed = 0
    real_files = 0
    non_test_real_files = 0

    for entry in raw_files:
        path = entry["path"]
        tags = classify_file(entry)
        identical = path in identical_set
        hits = scan_artifacts(entry, tags)
        artifact_hits.extend(hits)

        if not identical:
            real_files += 1
            all_tags.update(tags)
            loc_added += entry["added"]
            loc_removed += entry["removed"]
            if "tests" not in tags:
                non_test_real_files += 1

        if entry["status"] == "deleted" and path not in emptied_map:
            emptied_map[path] = {"path": path, "reason": "deleted", "removed_lines": entry["removed"]}
        elif (
            path not in emptied_map
            and entry["status"] == "modified"
            and entry["removed"] >= 10
            and entry["added"] <= entry["removed"] * 0.2
            and not entry["binary"]
        ):
            emptied_map[path] = {
                "path": path,
                "reason": "heuristic_shrunk_diff",
                "added_lines": entry["added"],
                "removed_lines": entry["removed"],
            }

        files_out.append(
            {
                "path": path,
                "status": entry["status"],
                "added": entry["added"],
                "removed": entry["removed"],
                "binary": entry["binary"],
                "blob_identical_to_base": identical,
                "surface_tags": tags,
                "artifact_count": len(hits),
            }
        )

    emptied_or_shrunk = [emptied_map[k] for k in sorted(emptied_map)]
    test_only_diff = real_files > 0 and non_test_real_files == 0
    activated_domains = compute_activated_domains(all_tags)
    mode_rec, escalation_reasons = compute_mode_recommendation(
        requested_mode=requested_mode,
        all_tags=all_tags,
        real_file_count=real_files,
        loc_added=loc_added,
        loc_removed=loc_removed,
        test_only_diff=test_only_diff,
        emptied_or_shrunk=emptied_or_shrunk,
    )

    return {
        "target": target_info,
        "summary": {
            "total_diff_files": len(raw_files),
            "real_changed_files": real_files,
            "loc_added": loc_added,
            "loc_removed": loc_removed,
            "test_only_diff": test_only_diff,
            "surface_tags": sorted(all_tags),
            "artifact_hits_count": len(artifact_hits),
        },
        "mode_recommendation": mode_rec,
        "escalation_reasons": escalation_reasons,
        "activated_domains": activated_domains,
        "files": files_out,
        "artifact_hits": artifact_hits,
        "emptied_or_shrunk": emptied_or_shrunk,
        "git_checks": git_checks,
        "gaps": gaps,
    }


def render_markdown(snapshot: dict[str, Any]) -> str:
    s = snapshot["summary"]
    t = snapshot["target"]
    lines = [
        "# Review Snapshot",
        "",
        f"- **Target**: `{t.get('kind')}` ({t.get('label')})",
        f"- **Files**: {s['real_changed_files']} real changed ({s['total_diff_files']} in diff) | `+{s['loc_added']}` / `-{s['loc_removed']}`",
        f"- **Test-only diff**: `{s['test_only_diff']}`",
        f"- **Recommended mode**: `{snapshot['mode_recommendation']}`"
        + (f" ({', '.join(snapshot['escalation_reasons'])})" if snapshot["escalation_reasons"] else ""),
        f"- **Activated domains**: {', '.join(snapshot['activated_domains'])}",
        f"- **Surface tags**: {', '.join(s['surface_tags']) if s['surface_tags'] else 'none'}",
        "",
        "## Changed Files",
        "",
        "| Path | Status | + | - | Tags | Identical to Base |",
        "|---|---|---:|---:|---|---|",
    ]
    for f in snapshot["files"]:
        tags = ", ".join(f["surface_tags"]) if f["surface_tags"] else "-"
        lines.append(
            f"| `{f['path']}` | {f['status']} | {f['added']} | {f['removed']} | {tags} | {f['blob_identical_to_base']} |"
        )
    if snapshot["artifact_hits"]:
        lines.extend(["", "## Artifact Hits", ""])
        for h in snapshot["artifact_hits"]:
            lines.append(f"- `{h['path']}:L{h['line']}` [{h['kind']}] `{h['snippet']}`")
    if snapshot["emptied_or_shrunk"]:
        lines.extend(["", "## Emptied or Significantly Shrunk Files", ""])
        for e in snapshot["emptied_or_shrunk"]:
            lines.append(f"- `{e['path']}` ({e['reason']})")
    if snapshot["gaps"]:
        lines.extend(["", "## Gaps", ""])
        for g in snapshot["gaps"]:
            lines.append(f"- {g}")
    return "\n".join(lines) + "\n"


def _self_test() -> int:
    sample_diff = "\n".join(
        [
            "diff --git a/src/auth/login.ts b/src/auth/login.ts",
            "index 1111111..2222222 100644",
            "--- a/src/auth/login.ts",
            "+++ b/src/auth/login.ts",
            "@@ -10,2 +10,4 @@ export function login(user: string) {",
            "   const token = signJwt(user);",
            "+  console.log(token);",
            "+  return token;",
            " }",
        ]
    )
    snap = build_snapshot(
        diff_text=sample_diff,
        target_info={"kind": "self-test", "label": "embedded"},
        requested_mode="standard",
        git_checks={"blob_identical_to_base": [], "same_path_exists_on_base": [], "self_reverting_paths": []},
        emptied_from_git=[],
        gaps=["embedded self-test"],
    )
    assert snap["mode_recommendation"] == "full", f"Expected full, got {snap['mode_recommendation']}"
    assert "auth" in snap["summary"]["surface_tags"]
    assert snap["summary"]["artifact_hits_count"] == 1
    assert "D3" in snap["activated_domains"]
    print("SELF-TEST PASS")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gather a deterministic Phase 1 code-review snapshot and pre-diff integrity report."
    )
    parser.add_argument("--repo-dir", default=".", help="Repository directory (default: current directory)")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--local", action="store_true", help="Inspect working tree diff against HEAD")
    mode_group.add_argument("--base", help="Base git ref for branch comparison")
    mode_group.add_argument("--commit", help="Single commit SHA to inspect (compared against parent)")
    mode_group.add_argument("--diff-file", help="Path to an existing unified diff file")
    parser.add_argument("--head", default="HEAD", help="Head git ref when --base is specified (default: HEAD)")
    parser.add_argument("--mode", choices=("quick", "standard", "full"), default="standard", help="Requested review mode")
    parser.add_argument("--out", help="Directory to write snapshot.json and diff.patch (prints compact summary)")
    fmt = parser.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="Emit JSON output (default)")
    fmt.add_argument("--markdown", action="store_true", help="Emit Markdown summary output")
    parser.add_argument("--self-test", action="store_true", help="Run embedded smoke test and exit")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        return _self_test()

    repo_dir = Path(args.repo_dir).resolve()
    git_checks: dict[str, list[str]] = {
        "blob_identical_to_base": [],
        "same_path_exists_on_base": [],
        "self_reverting_paths": [],
    }
    emptied_from_git: list[dict[str, Any]] = []
    gaps: list[str] = []

    if args.diff_file:
        diff_path = Path(args.diff_file)
        if not diff_path.is_file():
            print(f"ERROR: diff file not found: {diff_path}", file=sys.stderr)
            return 1
        diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
        target_info = {"kind": "diff-file", "label": str(diff_path)}
        gaps.append("Git history checks (blob-identical, same-path base collision, self-revert) skipped in --diff-file mode")
    elif args.commit:
        show_res = run_git(repo_dir, ["show", "--format=", "--patch", args.commit])
        if show_res.returncode != 0:
            print(f"ERROR: git show failed for {args.commit}: {show_res.stderr.strip()}", file=sys.stderr)
            return 1
        diff_text = show_res.stdout
        target_info = {"kind": "commit", "label": args.commit, "base": f"{args.commit}^", "head": args.commit}
        files_for_check = parse_unified_diff(diff_text)
        git_checks, emptied_from_git, g = run_git_history_checks(repo_dir, f"{args.commit}^", args.commit, files_for_check)
        gaps.extend(g)
    elif args.base:
        diff_res = run_git(repo_dir, ["diff", f"{args.base}...{args.head}"])
        if diff_res.returncode != 0:
            print(f"ERROR: git diff {args.base}...{args.head} failed: {diff_res.stderr.strip()}", file=sys.stderr)
            return 1
        diff_text = diff_res.stdout
        target_info = {"kind": "branch-diff", "label": f"{args.base}...{args.head}", "base": args.base, "head": args.head}
        files_for_check = parse_unified_diff(diff_text)
        git_checks, emptied_from_git, g = run_git_history_checks(repo_dir, args.base, args.head, files_for_check)
        gaps.extend(g)
    else:
        # Default: --local working tree diff against HEAD (unstaged + staged)
        diff_res = run_git(repo_dir, ["diff", "HEAD"])
        if diff_res.returncode != 0:
            # Fallback if repo has no commits yet
            diff_res = run_git(repo_dir, ["diff"])
            if diff_res.returncode != 0:
                print(f"ERROR: git diff failed: {diff_res.stderr.strip()}", file=sys.stderr)
                return 1
        diff_text = diff_res.stdout
        target_info = {"kind": "local", "label": "working-tree vs HEAD"}
        gaps.append("Git commit-range checks (self-reverting paths, same-path remote collision) skipped in --local mode")
        untracked = run_git(repo_dir, ["ls-files", "--others", "--exclude-standard"])
        if untracked.returncode == 0 and untracked.stdout.strip():
            count = len([ln for ln in untracked.stdout.splitlines() if ln.strip()])
            gaps.append(f"{count} untracked file(s) exist in working tree and are not included in git diff")

    snapshot = build_snapshot(
        diff_text=diff_text,
        target_info=target_info,
        requested_mode=args.mode,
        git_checks=git_checks,
        emptied_from_git=emptied_from_git,
        gaps=gaps,
    )

    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        snap_path = out_dir / "snapshot.json"
        patch_path = out_dir / "diff.patch"
        snap_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
        patch_path.write_text(diff_text, encoding="utf-8")
        compact = {
            "written": {"snapshot": str(snap_path), "diff": str(patch_path)},
            "summary": snapshot["summary"],
            "mode_recommendation": snapshot["mode_recommendation"],
            "escalation_reasons": snapshot["escalation_reasons"],
            "activated_domains": snapshot["activated_domains"],
            "gaps": snapshot["gaps"],
        }
        print(json.dumps(compact, indent=2))
        return 0

    if args.markdown:
        print(render_markdown(snapshot), end="")
    else:
        print(json.dumps(snapshot, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
