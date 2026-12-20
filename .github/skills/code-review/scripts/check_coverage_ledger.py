#!/usr/bin/env python3
"""Validate Phase 6 full-coverage code review report completeness & policy parity.

Pure Python stdlib. Exit codes:
  0  validation passed
  1  usage or IO error
  2  validation failure
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

EXPECTED_DOMAINS = [f"D{i}" for i in range(1, 13)]
VALID_STATUSES = {"PASS", "FINDING", "N/A", "GAP"}
VALID_VERDICTS = {"APPROVE", "REQUEST_CHANGES", "COMMENT"}

VERDICT_RE = re.compile(r"^\s*-\s*\*\*Verdict\*\*:\s*`?([A-Z_]+)`?\s*$", re.MULTILINE)
SUMMARY_COUNTS_RE = re.compile(
    r"\*\*High\*\*:\s*(\d+)\s*\|\s*\*\*Medium\*\*:\s*(\d+)\s*\|\s*\*\*Low\*\*:\s*(\d+)"
)
LEDGER_ROW_RE = re.compile(r"^\|\s*(D(?:1[0-2]|[1-9]))\s*\|([^|]*)\|([^|]*)\|([^|]*)\|")
FINDING_HEADER_RE = re.compile(r"^####\s*\[Severity:\s*(High|Medium|Low)\]\s*(.+?)\s*$", re.MULTILINE)
LOCATION_LINE_RE = re.compile(r":L?\d+\b")
FILLER_PATTERNS = [
    re.compile(r"\bLGTM\b", re.IGNORECASE),
    re.compile(r"\blooks\s+good\s+to\s+me\b", re.IGNORECASE),
    re.compile(r"\bgreat\s+job\b", re.IGNORECASE),
    re.compile(r"\bnice\s+work\b", re.IGNORECASE),
    re.compile(r"\bwell\s+done\b", re.IGNORECASE),
]
PLACEHOLDER_TEXT = {"", "-", "tbd", "todo", "n/a", "none"}


def strip_fenced_code_blocks(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def parse_ledger_rows(text: str) -> tuple[dict[str, dict[str, Any]], list[str]]:
    found: dict[str, dict[str, Any]] = {}
    invalid_statuses: list[str] = []

    for line in text.splitlines():
        m = LEDGER_ROW_RE.match(line.strip())
        if not m:
            continue
        dom_id = m.group(1).strip()
        raw_status = m.group(3).strip().strip("`").strip()
        notes = m.group(4).strip().strip("`").strip()

        status_token = raw_status.split()[0].upper() if raw_status else ""
        if status_token.startswith("FINDING"):
            status_norm = "FINDING"
            m_count = re.search(r"\((\d+)\)", raw_status)
            count = int(m_count.group(1)) if m_count else None
        elif status_token in VALID_STATUSES:
            status_norm = status_token
            count = None
        else:
            status_norm = raw_status
            count = None
            invalid_statuses.append(f"{dom_id}: invalid status '{raw_status}'")

        found[dom_id] = {
            "status": status_norm,
            "raw_status": raw_status,
            "finding_count": count,
            "notes": notes,
        }
    return found, invalid_statuses


def parse_findings(text: str) -> tuple[dict[str, int], list[str]]:
    counts = {"High": 0, "Medium": 0, "Low": 0}
    errors: list[str] = []
    matches = list(FINDING_HEADER_RE.finditer(text))
    for idx, m in enumerate(matches):
        severity = m.group(1)
        title = m.group(2)
        counts[severity] += 1
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        # Stop at the next level-2 or level-3 heading
        body = text[start:end]
        next_heading = re.search(r"^#{2,3}\s+", body, re.MULTILINE)
        if next_heading:
            body = body[: next_heading.start()]

        m_loc = re.search(r"^\s*-\s*\*\*Location\*\*:\s*(.+)$", body, re.MULTILINE)
        if not m_loc:
            errors.append(f"Finding '{title}': missing '- **Location**:'")
        else:
            loc_val = m_loc.group(1).strip()
            if not LOCATION_LINE_RE.search(loc_val):
                errors.append(f"Finding '{title}': Location '{loc_val}' missing line citation (e.g. :L123)")

        for field in ("Description", "Impact", "Proposed Solution"):
            if not re.search(rf"^\s*-\s*\*\*{re.escape(field)}\*\*:\s*\S", body, re.MULTILINE):
                errors.append(f"Finding '{title}': missing or empty '- **{field}**:'")

    return counts, errors


def validate_report(text: str, strict: bool = False) -> dict[str, Any]:
    clean_text = strip_fenced_code_blocks(text)
    policy_errors: list[str] = []
    warnings: list[str] = []

    m_verdict = VERDICT_RE.search(clean_text)
    verdict = m_verdict.group(1) if m_verdict else None
    if verdict is None:
        policy_errors.append("Missing '- **Verdict**: APPROVE | REQUEST_CHANGES | COMMENT' line")
    elif verdict not in VALID_VERDICTS:
        policy_errors.append(f"Invalid verdict '{verdict}' (expected one of {sorted(VALID_VERDICTS)})")

    m_counts = SUMMARY_COUNTS_RE.search(clean_text)
    summary_counts: dict[str, int] | None = None
    if m_counts:
        summary_counts = {
            "High": int(m_counts.group(1)),
            "Medium": int(m_counts.group(2)),
            "Low": int(m_counts.group(3)),
        }
    else:
        policy_errors.append("Missing summary counts line ('**High**: N | **Medium**: N | **Low**: N')")

    ledger, invalid_statuses = parse_ledger_rows(clean_text)
    domains_found = [d for d in EXPECTED_DOMAINS if d in ledger]
    domains_missing = [d for d in EXPECTED_DOMAINS if d not in ledger]

    for dom_id, info in ledger.items():
        if info["status"] in ("N/A", "GAP"):
            norm_notes = info["notes"].strip().lower()
            if norm_notes in PLACEHOLDER_TEXT or norm_notes.startswith("<"):
                policy_errors.append(f"{dom_id}: status '{info['status']}' requires a non-empty rationale in Evidence / Notes")

    actual_counts, finding_errors = parse_findings(clean_text)
    total_actual = sum(actual_counts.values())

    if summary_counts is not None and summary_counts != actual_counts:
        policy_errors.append(
            f"Summary counts {summary_counts} do not match parsed finding blocks {actual_counts}"
        )

    ledger_finding_domains = [d for d, info in ledger.items() if info["status"] == "FINDING"]
    if verdict == "APPROVE":
        if total_actual > 0 or (summary_counts and sum(summary_counts.values()) > 0):
            policy_errors.append("Verdict APPROVE is forbidden when any valid finding exists")
        if ledger_finding_domains:
            policy_errors.append(
                f"Verdict APPROVE is forbidden when ledger reports FINDING in {ledger_finding_domains}"
            )
    elif verdict == "REQUEST_CHANGES":
        has_thread_or_conflict = bool(
            re.search(r"\b(STILL_OPEN|PARTIALLY_ADDRESSED|merge conflict|unresolved thread)\b", clean_text, re.IGNORECASE)
        )
        if total_actual == 0 and not has_thread_or_conflict:
            policy_errors.append(
                "Verdict REQUEST_CHANGES requires at least one finding, unresolved thread, or merge conflict"
            )

    if strict:
        for pat in FILLER_PATTERNS:
            m = pat.search(clean_text)
            if m:
                policy_errors.append(f"Strict tone violation: prohibited filler phrase '{m.group(0)}'")

    ok = (
        not domains_missing
        and not invalid_statuses
        and not finding_errors
        and not policy_errors
    )

    return {
        "ok": ok,
        "verdict": verdict,
        "summary_counts": summary_counts,
        "actual_counts": actual_counts,
        "domains_found": domains_found,
        "domains_missing": domains_missing,
        "invalid_statuses": invalid_statuses,
        "finding_errors": finding_errors,
        "policy_errors": policy_errors,
        "warnings": warnings,
    }


def _make_sample_report(verdict: str, finding: bool) -> str:
    rows = []
    for i in range(1, 13):
        dom = f"D{i}"
        if finding and dom == "D3":
            rows.append(f"| {dom} | Security | FINDING (1) | Missing auth check in login.ts |")
        elif dom in ("D2", "D5", "D8", "D9", "D11"):
            rows.append(f"| {dom} | Domain {i} | N/A | Surface not touched in diff |")
        else:
            rows.append(f"| {dom} | Domain {i} | PASS | Reviewed hunk and callers |")
    finding_block = (
        "#### [Severity: High] Missing authorization check\n"
        "- **Location**: `src/auth/login.ts:L14`\n"
        "- **Domain**: D3\n"
        "- **Description**: Endpoint returns token without verifying role.\n"
        "- **Impact**: Unauthorized callers can obtain elevated tokens.\n"
        "- **Proposed Solution**: Guard with `requireRole(user)` before signing.\n"
        if finding
        else "No findings.\n"
    )
    high = 1 if finding else 0
    return "\n".join(
        [
            "## Review Summary",
            f"- **Verdict**: {verdict}",
            f"- **High**: {high} | **Medium**: 0 | **Low**: 0",
            "",
            "## 12-Domain Coverage Ledger",
            "| ID | Domain | Status | Evidence / Notes |",
            "|---|---|---|---|",
            *rows,
            "",
            "## Findings",
            finding_block,
        ]
    )


def _self_test() -> int:
    good = validate_report(_make_sample_report("REQUEST_CHANGES", finding=True), strict=True)
    assert good["ok"], f"Expected valid report to pass: {good}"
    bad = validate_report(_make_sample_report("APPROVE", finding=True), strict=True)
    assert not bad["ok"] and any("APPROVE" in e for e in bad["policy_errors"]), f"Expected APPROVE+finding failure: {bad}"
    print("SELF-TEST PASS")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a Phase 6 full-coverage code review report ledger, citations, and verdict parity."
    )
    parser.add_argument("--input", help="Path to Markdown review report (reads stdin if omitted)")
    parser.add_argument("--json", action="store_true", help="Emit JSON result")
    parser.add_argument("--strict", action="store_true", help="Enforce strict neutral tone rules")
    parser.add_argument("--self-test", action="store_true", help="Run embedded smoke test and exit")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        return _self_test()

    if args.input:
        path = Path(args.input)
        if not path.is_file():
            print(f"ERROR: report file not found: {path}", file=sys.stderr)
            return 1
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        text = sys.stdin.read()

    result = validate_report(text, strict=args.strict)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"ledger-check: {status} (verdict={result['verdict']}, domains={len(result['domains_found'])}/12)")
        for label in ("domains_missing", "invalid_statuses", "finding_errors", "policy_errors"):
            for item in result[label]:
                print(f"  [{label}] {item}")
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
