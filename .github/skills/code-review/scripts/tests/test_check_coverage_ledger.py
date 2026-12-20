"""Unit tests for check_coverage_ledger.py."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_coverage_ledger  # noqa: E402


def _build_report(
    verdict: str = "APPROVE",
    high: int = 0,
    medium: int = 0,
    low: int = 0,
    ledger_overrides: dict[str, tuple[str, str]] | None = None,
    drop_domains: set[str] | None = None,
    findings_text: str = "No findings.",
    extra_prose: str = "",
) -> str:
    overrides = ledger_overrides or {}
    dropped = drop_domains or set()
    rows = []
    for i in range(1, 13):
        dom = f"D{i}"
        if dom in dropped:
            continue
        status, note = overrides.get(dom, ("PASS", f"Audited {dom}"))
        rows.append(f"| {dom} | Domain {i} | {status} | {note} |")
    return "\n".join(
        [
            "## Review Summary",
            f"- **Verdict**: {verdict}",
            f"- **High**: {high} | **Medium**: {medium} | **Low**: {low}",
            "",
            "## 12-Domain Coverage Ledger",
            "| ID | Domain | Status | Evidence / Notes |",
            "|---|---|---|---|",
            *rows,
            "",
            "## Findings",
            findings_text,
            "",
            extra_prose,
        ]
    )


class TestCheckCoverageLedger(unittest.TestCase):
    def test_valid_approve_report_passes_strict(self) -> None:
        report = _build_report(verdict="APPROVE", ledger_overrides={"D5": ("N/A", "No SQL/migration files touched")})
        res = check_coverage_ledger.validate_report(report, strict=True)
        self.assertTrue(res["ok"], res)
        self.assertEqual(len(res["domains_found"]), 12)

    def test_valid_request_changes_with_finding_passes(self) -> None:
        finding = (
            "#### [Severity: Medium] Missing timeout on HTTP client\n"
            "- **Location**: `src/client.py:L42`\n"
            "- **Domain**: D2\n"
            "- **Description**: Request call omits timeout.\n"
            "- **Impact**: Worker hangs indefinitely on stalled peer.\n"
            "- **Proposed Solution**: Pass `timeout=10` to `requests.get`.\n"
        )
        report = _build_report(
            verdict="REQUEST_CHANGES",
            medium=1,
            ledger_overrides={"D2": ("FINDING (1)", "See client.py:L42")},
            findings_text=finding,
        )
        res = check_coverage_ledger.validate_report(report, strict=True)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["actual_counts"], {"High": 0, "Medium": 1, "Low": 0})

    def test_missing_domain_and_missing_na_rationale_fail(self) -> None:
        report = _build_report(
            drop_domains={"D7"},
            ledger_overrides={"D5": ("N/A", "-")},
        )
        res = check_coverage_ledger.validate_report(report)
        self.assertFalse(res["ok"])
        self.assertEqual(res["domains_missing"], ["D7"])
        self.assertTrue(any("D5" in e for e in res["policy_errors"]))

    def test_approve_with_finding_contradiction_fails(self) -> None:
        finding = (
            "#### [Severity: High] Broken guard\n"
            "- **Location**: `src/app.py:L9`\n"
            "- **Description**: Guard skipped.\n"
            "- **Impact**: Auth bypass.\n"
            "- **Proposed Solution**: Restore guard.\n"
        )
        report = _build_report(
            verdict="APPROVE",
            high=1,
            ledger_overrides={"D3": ("FINDING (1)", "Auth bypass")},
            findings_text=finding,
        )
        res = check_coverage_ledger.validate_report(report)
        self.assertFalse(res["ok"])
        self.assertTrue(any("APPROVE" in e for e in res["policy_errors"]))

    def test_count_mismatch_and_missing_line_citation_fail(self) -> None:
        finding = (
            "#### [Severity: Low] Unused helper\n"
            "- **Location**: `src/util.py`\n"
            "- **Description**: Helper never called.\n"
            "- **Impact**: Dead code.\n"
            "- **Proposed Solution**: Remove helper.\n"
        )
        report = _build_report(verdict="REQUEST_CHANGES", low=2, findings_text=finding)
        res = check_coverage_ledger.validate_report(report)
        self.assertFalse(res["ok"])
        self.assertTrue(any("do not match" in e for e in res["policy_errors"]))
        self.assertTrue(any("line citation" in e for e in res["finding_errors"]))

    def test_strict_flags_filler_phrases_outside_code_fences(self) -> None:
        report_bad = _build_report(extra_prose="Overall LGTM, great job!")
        res_bad = check_coverage_ledger.validate_report(report_bad, strict=True)
        self.assertFalse(res_bad["ok"])
        self.assertTrue(any("LGTM" in e for e in res_bad["policy_errors"]))

        report_fenced = _build_report(extra_prose="```\nLGTM\n```")
        res_fenced = check_coverage_ledger.validate_report(report_fenced, strict=True)
        self.assertTrue(res_fenced["ok"], res_fenced)

    def test_cli_stdin_and_self_test(self) -> None:
        st = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_coverage_ledger.py"), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(st.returncode, 0, st.stderr)
        self.assertIn("SELF-TEST PASS", st.stdout)

        bad_report = _build_report(drop_domains={"D12"})
        cli = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_coverage_ledger.py"), "--json", "--strict"],
            input=bad_report,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(cli.returncode, 2)
        payload = json.loads(cli.stdout)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["domains_missing"], ["D12"])


if __name__ == "__main__":
    unittest.main()
