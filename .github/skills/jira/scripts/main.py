#!/usr/bin/env python3
"""
df.jira - Generic Jira REST API wrapper for searches and metadata (Python implementation).

This script provides a command-line interface to the Jira REST API v3,
supporting JQL searches, issue details, and metadata retrieval.
It is a dependency-free replacement for the legacy jira.sh script.
"""

import argparse
import sys

from jira.utils import die
from jira.auth import resolve_config, resolve_secret
from jira.client import JiraAPIError, JiraClient
from jira.formatters import flatten_adf, process_issue
from jira.commands.jql import cmd_jql
from jira.commands.issues import cmd_issues
from jira.commands.metadata import (
    cmd_fields, cmd_statuses, cmd_types,
    cmd_priorities, cmd_resolutions, cmd_projects
)
from jira.commands.users import cmd_users
from jira.commands.generic import cmd_call

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _self_test():
    sample_adf = {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Hello"}]}]}
    assert flatten_adf(sample_adf).strip() == "Hello"
    null_issue = {
        "id": "1",
        "key": "PROJ-1",
        "fields": {
            "summary": "Null test",
            "issuetype": None,
            "status": None,
            "priority": None,
            "comment": {"total": 1, "comments": [{"author": None, "body": sample_adf}]},
            "labels": None,
            "components": None,
        },
    }
    out = process_issue(null_issue, [], status_map={})
    assert out["key"] == "PROJ-1" and out["priority"] is None
    print("self-test : PASS")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Jira REST API v3 read-only CLI wrapper.")
    parser.add_argument("--url", help="Jira workspace URL")
    parser.add_argument("--user", help="Jira user email")
    parser.add_argument("--token", help="Jira API token")
    parser.add_argument("--project", help="Jira project key")
    parser.add_argument("--raw", action="store_true", help="Output raw response from API")
    parser.add_argument("--out", help="Write JSON output to file instead of stdout")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show verbose details")
    parser.add_argument("--self-test", action="store_true", help="Run built-in assertions and exit")

    sub_common = argparse.ArgumentParser(add_help=False)
    sub_common.add_argument("--url", default=argparse.SUPPRESS, help="Jira workspace URL")
    sub_common.add_argument("--user", default=argparse.SUPPRESS, help="Jira user email")
    sub_common.add_argument("--token", default=argparse.SUPPRESS, help="Jira API token")
    sub_common.add_argument("--project", default=argparse.SUPPRESS, help="Jira project key")
    sub_common.add_argument("--raw", action="store_true", default=argparse.SUPPRESS, help="Output raw response from API")
    sub_common.add_argument("--out", default=argparse.SUPPRESS, help="Write JSON output to file instead of stdout")
    sub_common.add_argument("-v", "--verbose", action="store_true", default=argparse.SUPPRESS, help="Show verbose details")

    subparsers = parser.add_subparsers(dest="subcommand")

    # JQL
    p_jql = subparsers.add_parser("jql", parents=[sub_common], help="Search for issues")
    p_jql.add_argument("query", help="JQL query string")
    p_jql.add_argument("--max-results", type=int, default=50)
    p_jql.add_argument("--all-pages", action="store_true", help="Follow nextPageToken until isLast is true")
    p_jql.add_argument("--fields", help="Comma-separated list of fields")
    p_jql.add_argument("--expand", default="", help="Comma-separated list of expand options")
    p_jql.add_argument("--full-issue", action="store_true", help="Include original JSON")
    p_jql.add_argument("--param", action="append", help="Extra API params (key=value)")

    # Issues
    p_issues = subparsers.add_parser("issues", parents=[sub_common], help="Fetch specific issue details")
    p_issues.add_argument("ids", nargs="+", help="Issue IDs or keys")
    p_issues.add_argument("--fields", help="Comma-separated list of fields")
    p_issues.add_argument("--expand", default="", help="Comma-separated list of expand options")
    p_issues.add_argument("--full-issue", action="store_true", help="Include original JSON")

    # Fields
    p_fields = subparsers.add_parser("fields", parents=[sub_common], help="List or search Jira fields")
    p_fields.add_argument("filter", nargs="?", help="Optional search pattern")

    # Statuses
    p_statuses = subparsers.add_parser("statuses", parents=[sub_common], help="List Jira statuses")
    p_statuses.add_argument("--category", help="Filter by category")

    # Metadata subcommands (no args needed)
    subparsers.add_parser("types", parents=[sub_common], help="List available issue types")
    subparsers.add_parser("priorities", parents=[sub_common], help="List priority levels")
    subparsers.add_parser("resolutions", parents=[sub_common], help="List resolution types")
    subparsers.add_parser("projects", parents=[sub_common], help="List available projects")

    # Users
    p_users = subparsers.add_parser("users", parents=[sub_common], help="Search for Jira users")
    p_users.add_argument("query", nargs="?", help="Search string")
    p_users.add_argument("--exact", action="store_true", help="Exact match")
    p_users.add_argument("--expand", help="Fields to expand")
    p_users.add_argument("--full", action="store_true", help="Full user object")
    p_users.add_argument("--max-results", type=int, default=50)

    # Call
    p_call = subparsers.add_parser("call", parents=[sub_common], help="Direct API call")
    p_call.add_argument("method", choices=["GET"])
    p_call.add_argument("endpoint")
    p_call.add_argument("payload", nargs="?", help="JSON payload string")

    args = parser.parse_args(argv)
    if args.self_test:
        return _self_test()
    if not args.subcommand:
        parser.error("the following arguments are required: subcommand")

    # Resolve credentials
    url = args.url or resolve_config("JIRA_URL")
    user = args.user or resolve_config("JIRA_USER")
    token = args.token or resolve_secret("JIRA_API_TOKEN")
    project = args.project or resolve_config("JIRA_PROJECT")

    if not url: die("Error: Jira URL is required.")
    if not user: die("Error: Jira User is required.")
    if not token: die("Error: Jira API Token is required.")

    if not url.startswith("http"):
        url = f"https://{url}"

    client = JiraClient(url, user, token, verbose=args.verbose)

    # Propagate optional JIRA_PROJECT fallback for subcommands that accept it.
    if project and not args.project:
        args.project = project

    # Command mapping
    command_map = {
        "jql": cmd_jql,
        "issues": cmd_issues,
        "fields": cmd_fields,
        "statuses": cmd_statuses,
        "types": cmd_types,
        "priorities": cmd_priorities,
        "resolutions": cmd_resolutions,
        "projects": cmd_projects,
        "users": cmd_users,
        "call": cmd_call
    }

    try:
        command_map[args.subcommand](client, args)
    except JiraAPIError as exc:
        die(str(exc))
    return 0

if __name__ == "__main__":
    sys.exit(main())
