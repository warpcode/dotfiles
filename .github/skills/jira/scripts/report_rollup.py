#!/usr/bin/env python3
"""
report_rollup.py

Deterministic Jira reporting aggregator for aging, blockers, workload-by-assignee,
epic completion %, and repeat status visits. Reads an exported JQL JSON file
(--input) or runs a paginated JQL query (--jql), writes processed issues and
`status_map` to --out if requested, and emits a compact summary JSON with explicit gaps[].

Usage:
  python3 <skill-dir>/scripts/report_rollup.py --input issues.json [--estimate-field customfield_10016]
  python3 <skill-dir>/scripts/report_rollup.py --jql "project = PROJ" [--out raw.json]
  python3 <skill-dir>/scripts/report_rollup.py --self-test
"""

import argparse
import json
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from jira.auth import resolve_config, resolve_secret
from jira.client import JIRA_API_VERSION, JiraAPIError, JiraClient, get_status_map
from jira.formatters import process_issue
from jira.utils import die, format_duration

BLOCKED_STATUS_KEYWORDS = ("blocked", "on hold", "impeded", "waiting")


def _extract_estimate(issue: dict, estimate_field: str | None) -> float | None:
    if not estimate_field:
        return None
    if estimate_field in issue and isinstance(issue[estimate_field], (int, float)):
        return float(issue[estimate_field])
    orig_fields = ((issue.get("original") or {}).get("fields") or {})
    val = orig_fields.get(estimate_field)
    if isinstance(val, (int, float)):
        return float(val)
    return None


def rollup_issues(
    issues: list[dict],
    status_map: dict[str, str | None] | None = None,
    estimate_field: str | None = None,
    extra_gaps: list[str] | None = None,
) -> dict:
    """Aggregate processed Jira issues into deterministic report metrics."""
    gaps = list(extra_gaps or [])
    if status_map is None or len(status_map) == 0:
        gaps.append("status_map_missing: status categories unavailable for completion/lead-time classification")

    status_counts: dict[str, int] = {}
    category_counts: dict[str, int] = {"To Do": 0, "In Progress": 0, "Done": 0, "Unknown": 0}
    workload: dict[str, dict] = {}
    aging_rows = []
    blockers = []
    repeat_visits = []
    lead_time_items = []
    lead_times = []
    missing_changelog_count = 0

    for issue in issues:
        key = issue.get("key")
        summary = issue.get("summary")
        status = issue.get("status") or "Unknown"
        assignee = issue.get("assignee") or "Unassigned"
        cat = (status_map or {}).get(status) or "Unknown"
        if cat not in category_counts:
            cat = "Unknown"

        status_counts[status] = status_counts.get(status, 0) + 1
        category_counts[cat] += 1

        w_entry = workload.setdefault(
            assignee,
            {"issues": 0, "done": 0, "in_progress": 0, "todo": 0, "estimate_total": 0.0, "estimate_present": 0},
        )
        w_entry["issues"] += 1
        if cat == "Done":
            w_entry["done"] += 1
        elif cat == "In Progress":
            w_entry["in_progress"] += 1
        elif cat == "To Do":
            w_entry["todo"] += 1

        est = _extract_estimate(issue, estimate_field)
        if est is not None:
            w_entry["estimate_total"] += est
            w_entry["estimate_present"] += 1

        metrics = issue.get("metrics")
        cur_sec = None
        cur_fmt = None
        rework = 0
        if isinstance(metrics, dict):
            cur_sec = metrics.get("current_status_duration_seconds")
            cur_fmt = metrics.get("current_status_duration_formatted")
            rework = metrics.get("rework_count") or 0
            if rework > 0:
                repeat_visits.append({
                    "key": key,
                    "summary": summary,
                    "status": status,
                    "repeat_visit_count": rework,
                    "status_visit_counts": metrics.get("status_visit_counts") or {},
                })
            lt_sec = metrics.get("lead_time_seconds")
            if isinstance(lt_sec, (int, float)) and not isinstance(lt_sec, bool):
                lead_times.append(int(lt_sec))
                lead_time_items.append({
                    "key": key,
                    "lead_time_seconds": int(lt_sec),
                    "lead_time_formatted": metrics.get("lead_time_formatted") or format_duration(int(lt_sec)),
                    "cycle_time_seconds": metrics.get("cycle_time_seconds"),
                    "cycle_time_formatted": metrics.get("cycle_time_formatted"),
                })
        else:
            missing_changelog_count += 1

        if cat != "Done":
            aging_rows.append({
                "key": key,
                "summary": summary,
                "assignee": assignee,
                "status": status,
                "category": cat,
                "current_status_duration_seconds": cur_sec,
                "current_status_duration_formatted": cur_fmt or (format_duration(cur_sec) if cur_sec is not None else None),
                "repeat_visit_count": rework,
            })

        if any(kw in status.lower() for kw in BLOCKED_STATUS_KEYWORDS):
            comments = (issue.get("comment") or {}).get("comments") or []
            latest_comment = comments[-1].get("body") if comments else None
            blockers.append({
                "key": key,
                "summary": summary,
                "assignee": assignee,
                "status": status,
                "current_status_duration_formatted": cur_fmt,
                "latest_comment": latest_comment,
            })

    if missing_changelog_count:
        gaps.append(
            f"missing_changelog_metrics: {missing_changelog_count} of {len(issues)} issue(s) lack changelog metrics"
        )

    aging_rows.sort(
        key=lambda r: (r["current_status_duration_seconds"] is None, -(r["current_status_duration_seconds"] or 0))
    )
    repeat_visits.sort(key=lambda r: -r["repeat_visit_count"])

    total = len(issues)
    done_count = category_counts["Done"]
    completion_pct = round((done_count / total) * 100, 1) if total else 0.0
    sorted_leads = sorted(lead_times)
    if sorted_leads:
        mid = len(sorted_leads) // 2
        median_lead = sorted_leads[mid] if len(sorted_leads) % 2 else round((sorted_leads[mid - 1] + sorted_leads[mid]) / 2)
        mean_lead = round(sum(sorted_leads) / len(sorted_leads))
    else:
        median_lead = None
        mean_lead = None

    return {
        "total_issues": total,
        "completion_pct": completion_pct,
        "time_basis": "Monday-Friday 09:00-17:30 UTC (8.5h/day) from changelog metrics",
        "status_counts": status_counts,
        "category_counts": category_counts,
        "observed_lead_time": {
            "count": len(sorted_leads),
            "mean_seconds": mean_lead,
            "mean_formatted": format_duration(mean_lead) if mean_lead is not None else None,
            "median_seconds": median_lead,
            "median_formatted": format_duration(median_lead) if median_lead is not None else None,
            "items": lead_time_items,
        },
        "blockers": blockers,
        "aging_non_done": aging_rows,
        "workload_by_assignee": workload,
        "repeat_status_visits": repeat_visits,
        "gaps": gaps,
    }


def fetch_paginated_jql(client, query: str, project_key: str | None = None, extra_fields: list[str] | None = None) -> tuple[list[dict], dict, list[str]]:
    """Fetch all pages for a JQL query with changelog expansion and explicit gaps."""
    gaps = []
    status_map = get_status_map(client, project_key)
    status_err = getattr(client, "_status_map_error", None)
    if status_err:
        gaps.append(f"status_map_error: {status_err}")

    fields = [
        "parent", "summary", "description", "status", "assignee",
        "issuetype", "comment", "created", "updated", "priority",
        "labels", "components",
    ]
    for f in extra_fields or []:
        if f not in fields:
            fields.append(f)

    endpoint = f"rest/api/{JIRA_API_VERSION}/search/jql"
    next_token = None
    seen_tokens = set()
    raw_issues = []

    while True:
        payload = {"jql": query, "maxResults": 100, "fields": fields, "expand": "changelog"}
        if next_token:
            payload["nextPageToken"] = next_token
        resp = client.call("POST", endpoint, payload)
        raw_issues.extend(resp.get("issues") or [])
        if "isLast" not in resp:
            gaps.append("pagination_unknown: Jira response omitted 'isLast'; results may be incomplete")
            break
        if resp.get("isLast") is True:
            break
        if not resp.get("nextPageToken"):
            gaps.append("pagination_incomplete: isLast is not true but nextPageToken is missing")
            break
        next_token = resp.get("nextPageToken")
        if next_token in seen_tokens:
            gaps.append(f"pagination_cycle: repeated nextPageToken {next_token}")
            break
        seen_tokens.add(next_token)

    processed = [
        process_issue(raw, ["changelog"], full_issue=bool(extra_fields), status_map=status_map)
        for raw in raw_issues
    ]
    return processed, status_map, gaps


def _self_test() -> int:
    issues = [
        {
            "key": "PROJ-1",
            "summary": "Blocked task",
            "status": "Blocked",
            "assignee": "Alice",
            "comment": {"comments": [{"body": "Waiting on upstream"}]},
            "metrics": {
                "current_status_duration_seconds": 3600,
                "current_status_duration_formatted": "1h",
                "rework_count": 1,
                "status_visit_counts": {"In Progress": 2, "Blocked": 1},
            },
        },
        {
            "key": "PROJ-2",
            "summary": "Finished task",
            "status": "Done",
            "assignee": "Bob",
            "comment": {"comments": []},
            "metrics": {
                "current_status_duration_seconds": 600,
                "current_status_duration_formatted": "10m",
                "rework_count": 0,
                "status_visit_counts": {"Done": 1},
            },
        },
    ]
    report = rollup_issues(issues, status_map={"Blocked": "In Progress", "Done": "Done"})
    assert report["total_issues"] == 2
    assert report["completion_pct"] == 50.0
    assert len(report["blockers"]) == 1
    assert len(report["repeat_status_visits"]) == 1
    assert report["gaps"] == []
    print("self-test : PASS")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, help="Existing JQL JSON file (from main.py jql)")
    ap.add_argument("--jql", help="Live JQL query to fetch all pages with changelog")
    ap.add_argument("--statuses", type=Path, help="Optional JSON file mapping status names to categories")
    ap.add_argument("--estimate-field", help="Optional custom field ID for story-point/estimate totals")
    ap.add_argument("--url", help="Jira workspace URL (live mode)")
    ap.add_argument("--user", help="Jira user email (live mode)")
    ap.add_argument("--token", help="Jira API token (live mode)")
    ap.add_argument("--project", help="Jira project key")
    ap.add_argument("--out", type=Path, help="Write processed issues, status_map, and gaps JSON to this path (live mode)")
    ap.add_argument("--json", action="store_true", help="Emit JSON summary (default)")
    ap.add_argument("--self-test", action="store_true", help="Run built-in assertions and exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if not args.input and not args.jql:
        ap.error("provide either --input <file.json> or --jql <query>")

    status_map = None
    if args.statuses:
        raw_st = json.loads(args.statuses.read_text(encoding="utf-8"))
        status_map = {
            (v.get("name") if isinstance(v, dict) else k): (v.get("category") if isinstance(v, dict) else v)
            for k, v in raw_st.items()
        }

    extra_gaps = []
    if args.input:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        issues = payload.get("issues") if isinstance(payload, dict) else payload
        if status_map is None and isinstance(payload, dict) and isinstance(payload.get("status_map"), dict) and payload.get("status_map"):
            status_map = payload["status_map"]
        if isinstance(payload, dict) and payload.get("isLast") is False:
            extra_gaps.append("input_incomplete: source JSON has isLast=false")
        if isinstance(payload, dict) and payload.get("gaps"):
            extra_gaps.extend(payload["gaps"])
    else:
        url = args.url or resolve_config("JIRA_URL")
        user = args.user or resolve_config("JIRA_USER")
        token = args.token or resolve_secret("JIRA_API_TOKEN")
        project = args.project or resolve_config("JIRA_PROJECT")
        if not url:
            die("Error: Jira URL is required.")
        if not user:
            die("Error: Jira User is required.")
        if not token:
            die("Error: Jira API Token is required.")
        if not url.startswith("http"):
            url = f"https://{url}"
        client = JiraClient(url, user, token)
        extra = [args.estimate_field] if args.estimate_field else []
        try:
            issues, fetched_map, fetch_gaps = fetch_paginated_jql(client, args.jql, project_key=project, extra_fields=extra)
        except JiraAPIError as exc:
            die(str(exc))
        if status_map is None:
            status_map = fetched_map
        extra_gaps.extend(fetch_gaps)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps({"issues": issues, "status_map": status_map, "gaps": extra_gaps}, indent=2) + "\n", encoding="utf-8")

    report = rollup_issues(
        issues or [],
        status_map=status_map,
        estimate_field=args.estimate_field,
        extra_gaps=extra_gaps,
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
