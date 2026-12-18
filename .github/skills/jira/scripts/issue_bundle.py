#!/usr/bin/env python3
"""
issue_bundle.py

Single-call read-only Jira gather bundle for issue/epic assessment.
Fetches the target issue, direct children (parent = KEY), subtasks, comments,
attachments, and issuelinks in one snapshot, emitting explicit gaps[] for any
inaccessible or truncated sub-query.

Usage:
  python3 <skill-dir>/scripts/issue_bundle.py PROJ-123 [--out bundle.json] [--json]
  python3 <skill-dir>/scripts/issue_bundle.py --self-test
"""

import argparse
import json
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from jira.auth import resolve_secret
from jira.client import JIRA_API_VERSION, JiraClient, get_status_map
from jira.formatters import process_issue
from jira.utils import die

ASSESSMENT_FIELDS = [
    "summary",
    "status",
    "description",
    "issuelinks",
    "parent",
    "subtasks",
    "comment",
    "attachment",
    "assignee",
    "priority",
    "issuetype",
    "labels",
    "components",
    "created",
    "updated",
]


def _extract_links(raw_issue: dict) -> list[dict]:
    fields = raw_issue.get("fields") or {}
    links = []
    for link in fields.get("issuelinks") or []:
        if not isinstance(link, dict):
            continue
        link_type = (link.get("type") or {}).get("name")
        if "inwardIssue" in link and isinstance(link["inwardIssue"], dict):
            inward = link["inwardIssue"]
            links.append({
                "direction": "inward",
                "relation": (link.get("type") or {}).get("inward") or link_type,
                "key": inward.get("key"),
                "summary": (inward.get("fields") or {}).get("summary"),
                "status": ((inward.get("fields") or {}).get("status") or {}).get("name"),
            })
        if "outwardIssue" in link and isinstance(link["outwardIssue"], dict):
            outward = link["outwardIssue"]
            links.append({
                "direction": "outward",
                "relation": (link.get("type") or {}).get("outward") or link_type,
                "key": outward.get("key"),
                "summary": (outward.get("fields") or {}).get("summary"),
                "status": ((outward.get("fields") or {}).get("status") or {}).get("name"),
            })
    return links


def gather_issue_bundle(client, key: str, project_key: str | None = None, max_children: int = 100) -> dict:
    """Gather a single Jira issue plus children, subtasks, and dependency links."""
    gaps = []
    status_map = get_status_map(client, project_key)
    status_err = getattr(client, "_status_map_error", None)
    if status_err:
        gaps.append(f"status_map_error: {status_err}")

    bulk_endpoint = f"rest/api/{JIRA_API_VERSION}/issue/bulkfetch"
    primary_resp = client.call(
        "POST",
        bulk_endpoint,
        {"issueIdsOrKeys": [key], "fields": ASSESSMENT_FIELDS},
    )
    raw_issues = primary_resp.get("issues") or []
    if not raw_issues:
        gaps.append(f"issue_not_found: {key}")
        return {
            "key": key,
            "issue": None,
            "children": [],
            "subtasks": [],
            "issuelinks": [],
            "attachments": [],
            "gaps": gaps,
        }

    raw_primary = raw_issues[0]
    primary = process_issue(raw_primary, [], status_map=status_map)
    fields = raw_primary.get("fields") or {}
    links = _extract_links(raw_primary)
    attachments = [
        {
            "filename": a.get("filename"),
            "mimeType": a.get("mimeType"),
            "content": a.get("content"),
        }
        for a in (fields.get("attachment") or [])
        if isinstance(a, dict)
    ]

    children = []
    jql_endpoint = f"rest/api/{JIRA_API_VERSION}/search/jql"
    next_token = None
    seen_tokens = set()
    while True:
        payload = {
            "jql": f'parent = "{key}" ORDER BY key ASC',
            "maxResults": max_children,
            "fields": ASSESSMENT_FIELDS,
        }
        if next_token:
            payload["nextPageToken"] = next_token
        try:
            child_resp = client.call("POST", jql_endpoint, payload)
        except BaseException as exc:
            gaps.append(f"children_fetch_error: {exc}")
            break
        for child_raw in child_resp.get("issues") or []:
            child_proc = process_issue(child_raw, [], status_map=status_map)
            child_proc["issuelinks"] = _extract_links(child_raw)
            children.append(child_proc)
        if "isLast" not in child_resp:
            gaps.append("children_pagination_unknown: response omitted 'isLast'")
            break
        if child_resp.get("isLast") is True or not child_resp.get("nextPageToken"):
            break
        next_token = child_resp.get("nextPageToken")
        if next_token in seen_tokens:
            gaps.append(f"children_pagination_cycle: {next_token}")
            break
        seen_tokens.add(next_token)

    subtask_keys = [
        st.get("key")
        for st in (fields.get("subtasks") or [])
        if isinstance(st, dict) and st.get("key")
    ]
    seen_child_keys = {c.get("key") for c in children}
    missing_subtasks = [k for k in subtask_keys if k not in seen_child_keys]
    subtasks = []
    if missing_subtasks:
        try:
            st_resp = client.call(
                "POST",
                bulk_endpoint,
                {"issueIdsOrKeys": missing_subtasks, "fields": ASSESSMENT_FIELDS},
            )
            for st_raw in st_resp.get("issues") or []:
                subtasks.append(process_issue(st_raw, [], status_map=status_map))
        except BaseException as exc:
            gaps.append(f"subtasks_fetch_error: {exc}")

    return {
        "key": primary.get("key") or key,
        "issue": primary,
        "children": children,
        "subtasks": subtasks,
        "issuelinks": links,
        "attachments": attachments,
        "gaps": gaps,
    }


def _self_test() -> int:
    class _MockClient:
        def call(self, method, endpoint, payload=None, query_params=None):
            if endpoint.endswith("/statuses") or endpoint.endswith("/status"):
                return [{"name": "In Progress", "statusCategory": {"name": "In Progress"}}]
            if endpoint.endswith("/issue/bulkfetch"):
                return {
                    "issues": [{
                        "id": "10",
                        "key": "PROJ-1",
                        "fields": {
                            "summary": "Epic",
                            "status": {"name": "In Progress"},
                            "issuetype": {"name": "Epic"},
                            "priority": None,
                            "comment": {"total": 0, "comments": []},
                            "issuelinks": [{
                                "type": {"name": "Blocks", "outward": "blocks"},
                                "outwardIssue": {"key": "PROJ-3", "fields": {"summary": "Dep", "status": {"name": "To Do"}}},
                            }],
                            "subtasks": [],
                            "attachment": [],
                        },
                    }]
                }
            if endpoint.endswith("/search/jql"):
                return {
                    "isLast": True,
                    "issues": [{
                        "id": "11",
                        "key": "PROJ-2",
                        "fields": {
                            "summary": "Child",
                            "status": {"name": "In Progress"},
                            "issuetype": {"name": "Task"},
                            "comment": {"total": 0, "comments": []},
                        },
                    }],
                }
            raise AssertionError(f"unexpected endpoint: {endpoint}")

    bundle = gather_issue_bundle(_MockClient(), "PROJ-1", project_key="PROJ")
    assert bundle["key"] == "PROJ-1"
    assert len(bundle["children"]) == 1
    assert len(bundle["issuelinks"]) == 1
    assert bundle["gaps"] == []
    print("self-test : PASS")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", nargs="?", help="Jira issue or epic key (e.g., PROJ-123)")
    ap.add_argument("--url", help="Jira workspace URL")
    ap.add_argument("--user", help="Jira user email")
    ap.add_argument("--token", help="Jira API token")
    ap.add_argument("--project", help="Jira project key")
    ap.add_argument("--out", help="Write JSON bundle to file instead of stdout")
    ap.add_argument("--json", action="store_true", help="Emit JSON output (default)")
    ap.add_argument("--self-test", action="store_true", help="Run built-in assertions and exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if not args.key:
        ap.error("issue key is required")

    url = args.url or resolve_secret("JIRA_URL")
    user = args.user or resolve_secret("JIRA_USER")
    token = args.token or resolve_secret("JIRA_API_TOKEN")
    project = args.project or resolve_secret("JIRA_PROJECT")
    if not url:
        die("Error: Jira URL is required.")
    if not user:
        die("Error: Jira User is required.")
    if not token:
        die("Error: Jira API Token is required.")
    if not url.startswith("http"):
        url = f"https://{url}"

    client = JiraClient(url, user, token)
    bundle = gather_issue_bundle(client, args.key, project_key=project)
    rendered = json.dumps(bundle, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
