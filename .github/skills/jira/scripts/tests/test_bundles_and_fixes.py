import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import issue_bundle
import main as jira_main
import report_rollup
from jira.client import JiraAPIError, get_status_map
from jira.commands.issues import cmd_issues
from jira.commands.jql import cmd_jql
from jira.commands.metadata import cmd_statuses
from jira.formatters import process_issue


class TestJiraFixesAndBundles(unittest.TestCase):
    def test_process_issue_handles_null_fields(self):
        raw = {
            "id": "1",
            "key": "PROJ-10",
            "fields": {
                "summary": "Null test",
                "issuetype": None,
                "status": None,
                "priority": None,
                "comment": {"total": 1, "comments": [{"author": None, "body": None}]},
                "labels": None,
                "components": None,
            },
            "changelog": {
                "histories": [{"id": "h1", "author": None, "created": "2026-01-01T10:00:00.000+0000", "items": []}]
            },
            "transitions": [{"id": "t1", "name": "Start", "to": None}],
        }
        out = process_issue(raw, ["changelog", "transitions"], status_map={})
        self.assertEqual(out["key"], "PROJ-10")
        self.assertIsNone(out["priority"])
        self.assertIsNone(out["status"])
        self.assertIsNone(out["changelog"]["histories"][0]["author"])
        self.assertIsNone(out["transitions"][0]["statusName"])

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_cmd_statuses_category_handles_none(self, mock_stdout):
        client = MagicMock()
        client.call.return_value = [
            {"id": "1", "name": "Broken", "statusCategory": None},
            {"id": "2", "name": "In Progress", "statusCategory": {"name": "In Progress"}},
        ]
        args = MagicMock(project=None, raw=False, category="in-progress")
        cmd_statuses(client, args)
        res = json.loads(mock_stdout.getvalue())
        self.assertEqual(list(res.keys()), ["2"])

    def test_status_map_surfaces_error_on_global_failure(self):
        client = MagicMock()
        client.call.side_effect = RuntimeError("403 Forbidden")
        with patch("sys.stderr", new_callable=io.StringIO):
            res = get_status_map(client, "PROJ")
        self.assertEqual(res, {})
        self.assertIn("403 Forbidden", client._status_map_error)

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_cmd_jql_all_pages_and_missing_is_last_gap(self, mock_stdout):
        client = MagicMock()
        client.call.side_effect = [
            {"isLast": False, "nextPageToken": "tok2", "issues": [{"id": "1", "key": "PROJ-1", "fields": {}}]},
            {"issues": [{"id": "2", "key": "PROJ-2", "fields": {}}]},
        ]
        args = MagicMock(
            query="project = PROJ",
            max_results=50,
            fields=None,
            expand="",
            full_issue=False,
            param=None,
            raw=False,
            all_pages=True,
            out=None,
            project="PROJ",
        )
        cmd_jql(client, args)
        res = json.loads(mock_stdout.getvalue())
        self.assertEqual(res["resultsOnPage"], 2)
        self.assertIsNone(res["isLast"])
        self.assertTrue(any("pagination_unknown" in g for g in res["gaps"]))

    def test_issue_bundle_gathers_children_links_and_gaps(self):
        self.assertEqual(issue_bundle.main(["--self-test"]), 0)

    def test_report_rollup_aggregates_and_reports_gaps(self):
        self.assertEqual(report_rollup.main(["--self-test"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "in.json"
            p.write_text(json.dumps({"isLast": False, "issues": [{"key": "PROJ-1", "status": "To Do", "assignee": "Ada"}]}))
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                rc = report_rollup.main(["--input", str(p)])
            self.assertEqual(rc, 0)
            data = json.loads(out.getvalue())
            self.assertTrue(any("input_incomplete" in g for g in data["gaps"]))
            self.assertTrue(any("status_map_missing" in g for g in data["gaps"]))

    def test_main_self_test(self):
        self.assertEqual(jira_main.main(["--self-test"]), 0)

    def test_main_subcommand_out_and_optional_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            nested_jql = Path(tmp) / "sub" / "dir" / "jql.json"
            nested_fields = Path(tmp) / "meta" / "fields.json"
            mock_client = MagicMock()
            mock_client.call.side_effect = [
                {"isLast": True, "issues": [{"id": "1", "key": "PROJ-1", "fields": {"summary": "Hi"}}]},
                [{"id": "summary", "name": "Summary"}],
            ]
            with patch.dict(os.environ, {"JIRA_PROJECT": ""}, clear=False), \
                 patch.object(jira_main, "resolve_config", side_effect=lambda k: {"JIRA_URL": "https://jira.example", "JIRA_USER": "u"}.get(k)), \
                 patch.object(jira_main, "resolve_secret", side_effect=lambda k: {"JIRA_API_TOKEN": "tok"}.get(k)), \
                 patch.object(jira_main, "JiraClient", return_value=mock_client):
                rc1 = jira_main.main(["jql", "project = PROJ", "--out", str(nested_jql)])
                rc2 = jira_main.main(["fields", "--out", str(nested_fields)])
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertEqual(json.loads(nested_jql.read_text())["issues"][0]["key"], "PROJ-1")
            self.assertEqual(json.loads(nested_fields.read_text())["summary"], "Summary")

    def test_main_exits_one_on_jira_api_error(self):
        mock_client = MagicMock()
        mock_client.call.side_effect = JiraAPIError("Forbidden (403).")
        with patch.object(jira_main, "resolve_config", side_effect=lambda k: {"JIRA_URL": "https://jira.example", "JIRA_USER": "u"}.get(k)), \
             patch.object(jira_main, "resolve_secret", side_effect=lambda k: {"JIRA_API_TOKEN": "tok"}.get(k)), \
             patch.object(jira_main, "JiraClient", return_value=mock_client), \
             patch("sys.stderr", new_callable=io.StringIO) as err_buf:
            with self.assertRaises(SystemExit) as ctx:
                jira_main.main(["fields"])
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("Forbidden (403).", err_buf.getvalue())

    def test_cmd_jql_raw_all_pages_and_cmd_issues_raw_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            jql_out = Path(tmp) / "a" / "raw_jql.json"
            issues_out = Path(tmp) / "b" / "raw_issues.json"
            client = MagicMock()
            client.call.side_effect = [
                {"isLast": False, "nextPageToken": "p2", "issues": [{"id": "1", "key": "P-1"}]},
                {"isLast": True, "issues": [{"id": "2", "key": "P-2"}]},
                {"issues": [{"id": "3", "key": "P-3"}]},
            ]
            jql_args = MagicMock(
                query="project = P",
                max_results=50,
                fields=None,
                expand="",
                full_issue=False,
                param=None,
                raw=True,
                all_pages=True,
                out=str(jql_out),
                project=None,
            )
            cmd_jql(client, jql_args)
            jql_data = json.loads(jql_out.read_text())
            self.assertTrue(jql_data["isLast"])
            self.assertEqual([i["key"] for i in jql_data["issues"]], ["P-1", "P-2"])

            issues_args = MagicMock(ids=["P-3"], fields=None, expand="", full_issue=False, raw=True, out=str(issues_out), project=None)
            cmd_issues(client, issues_args)
            issues_data = json.loads(issues_out.read_text())
            self.assertEqual(issues_data["issues"][0]["key"], "P-3")

    def test_cmd_issues_non_raw_defaults_is_last_and_surfaces_issue_errors(self):
        client = MagicMock()
        client._status_map_error = None
        client.call.side_effect = [
            {"issues": [{"id": "1", "key": "P-1", "fields": {"summary": "OK"}}]},
            {"issues": [{"id": "1", "key": "P-1", "fields": {"summary": "OK"}}], "issueErrors": [{"key": "P-999", "status": 404}]},
        ]
        with patch("sys.stdout", new_callable=io.StringIO) as out1:
            cmd_issues(client, MagicMock(ids=["P-1"], fields=None, expand="", full_issue=False, raw=False, out=None, project=None))
        data1 = json.loads(out1.getvalue())
        self.assertIs(data1["isLast"], True)
        self.assertNotIn("gaps", data1)

        with patch("sys.stdout", new_callable=io.StringIO) as out2:
            cmd_issues(client, MagicMock(ids=["P-1", "P-999"], fields=None, expand="", full_issue=False, raw=False, out=None, project=None))
        data2 = json.loads(out2.getvalue())
        self.assertIs(data2["isLast"], True)
        self.assertEqual(len(data2["gaps"]), 1)
        self.assertIn("issue_error:", data2["gaps"][0])
        self.assertIn("P-999", data2["gaps"][0])

    def test_issue_bundle_collects_child_subtasks_chunks_100_and_propagates_api_error_msg(self):
        subtask_refs = [{"key": f"P-{100 + i}"} for i in range(105)]
        bulk_batches = []

        class _Client:
            def call(self, method, endpoint, payload=None, query_params=None):
                if endpoint.endswith("/statuses") or endpoint.endswith("/status"):
                    return [{"name": "To Do", "statusCategory": {"name": "To Do"}}]
                if endpoint.endswith("/search/jql"):
                    return {
                        "isLast": True,
                        "issues": [{
                            "id": "2",
                            "key": "P-2",
                            "fields": {
                                "summary": "Story",
                                "status": {"name": "To Do"},
                                "issuetype": {"name": "Story"},
                                "subtasks": subtask_refs,
                                "comment": {"total": 0, "comments": []},
                            },
                        }],
                    }
                if endpoint.endswith("/issue/bulkfetch"):
                    keys = (payload or {}).get("issueIdsOrKeys") or []
                    if keys == ["P-1"]:
                        return {
                            "issues": [{
                                "id": "1",
                                "key": "P-1",
                                "fields": {
                                    "summary": "Epic",
                                    "status": {"name": "To Do"},
                                    "issuetype": {"name": "Epic"},
                                    "subtasks": [],
                                    "comment": {"total": 0, "comments": []},
                                },
                            }]
                        }
                    bulk_batches.append(len(keys))
                    return {
                        "issues": [
                            {"id": k, "key": k, "fields": {"summary": k, "status": {"name": "To Do"}, "comment": {"total": 0, "comments": []}}}
                            for k in keys
                        ]
                    }
                raise AssertionError(endpoint)

        bundle = issue_bundle.gather_issue_bundle(_Client(), "P-1", project_key="P")
        self.assertEqual(bulk_batches, [100, 5])
        self.assertEqual(len(bundle["subtasks"]), 105)
        self.assertEqual(bundle["gaps"], [])

        class _ErrorClient:
            def call(self, method, endpoint, payload=None, query_params=None):
                if endpoint.endswith("/status"):
                    return []
                if endpoint.endswith("/issue/bulkfetch"):
                    return {"issues": [{"id": "1", "key": "P-1", "fields": {"summary": "Epic", "subtasks": [], "comment": {"total": 0, "comments": []}}}]}
                if endpoint.endswith("/search/jql"):
                    raise JiraAPIError("Authentication failed (401).")
                return []

        err_bundle = issue_bundle.gather_issue_bundle(_ErrorClient(), "P-1")
        self.assertTrue(any("Authentication failed (401)." in g for g in err_bundle["gaps"]), err_bundle)

    def test_report_rollup_embeds_status_map_and_observed_lead_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_out = Path(tmp) / "exported.json"
            client = MagicMock()
            client._status_map_error = None
            client.call.side_effect = [
                [{"name": "Done", "statusCategory": {"name": "Done"}}],
                {
                    "isLast": True,
                    "issues": [{
                        "id": "1",
                        "key": "P-1",
                        "fields": {
                            "summary": "Done task",
                            "status": {"name": "Done"},
                            "created": "2026-01-05T09:00:00.000+0000",
                            "updated": "2026-01-05T11:00:00.000+0000",
                            "comment": {"total": 0, "comments": []},
                        },
                        "changelog": {
                            "histories": [{
                                "id": "h1",
                                "created": "2026-01-05T11:00:00.000+0000",
                                "items": [{"field": "status", "fromString": "To Do", "toString": "Done"}],
                            }]
                        },
                    }],
                },
            ]
            with patch.object(report_rollup, "resolve_config", side_effect=lambda k: {"JIRA_URL": "https://jira.example", "JIRA_USER": "u"}.get(k)), \
                 patch.object(report_rollup, "resolve_secret", side_effect=lambda k: {"JIRA_API_TOKEN": "tok"}.get(k)), \
                 patch.object(report_rollup, "JiraClient", return_value=client), \
                 patch("sys.stdout", new_callable=io.StringIO):
                rc1 = report_rollup.main(["--jql", "project = P", "--out", str(raw_out)])
            self.assertEqual(rc1, 0)
            exported = json.loads(raw_out.read_text())
            self.assertEqual(exported["status_map"], {"Done": "Done"})

            with patch("sys.stdout", new_callable=io.StringIO) as out2:
                rc2 = report_rollup.main(["--input", str(raw_out)])
            self.assertEqual(rc2, 0)
            rep = json.loads(out2.getvalue())
            self.assertEqual(rep["completion_pct"], 100.0)
            self.assertEqual(rep["observed_lead_time"]["count"], 1)
            self.assertGreater(rep["observed_lead_time"]["mean_seconds"], 0)
            self.assertEqual(rep["gaps"], [])

    def test_issue_bundle_and_rollup_surface_issue_errors_and_incomplete_pagination(self):
        class _IssueErrorsAndTruncatedChildrenClient:
            def call(self, method, endpoint, payload=None, query_params=None):
                if endpoint.endswith("/status"):
                    return []
                if endpoint.endswith("/issue/bulkfetch"):
                    keys = (payload or {}).get("issueIdsOrKeys") or []
                    if keys == ["P-MISSING"]:
                        return {"issues": [], "issueErrors": [{"key": "P-MISSING", "status": 404}]}
                    if keys == ["P-1"]:
                        return {
                            "issues": [{
                                "id": "1",
                                "key": "P-1",
                                "fields": {
                                    "summary": "Epic",
                                    "subtasks": [{"key": "P-SUB-OK"}, {"key": "P-SUB-403"}],
                                    "comment": {"total": 0, "comments": []},
                                },
                            }],
                            "issueErrors": [{"key": "P-WARN", "status": 403}],
                        }
                    return {
                        "issues": [{"id": "2", "key": "P-SUB-OK", "fields": {"summary": "Sub OK", "comment": {"total": 0, "comments": []}}}],
                        "issueErrors": [{"key": "P-SUB-403", "status": 403}],
                    }
                if endpoint.endswith("/search/jql"):
                    return {"isLast": False, "issues": []}
                raise AssertionError(endpoint)

        missing_bundle = issue_bundle.gather_issue_bundle(_IssueErrorsAndTruncatedChildrenClient(), "P-MISSING")
        self.assertIsNone(missing_bundle["issue"])
        self.assertTrue(any("primary_issue_error:" in g for g in missing_bundle["gaps"]), missing_bundle)

        partial_bundle = issue_bundle.gather_issue_bundle(_IssueErrorsAndTruncatedChildrenClient(), "P-1")
        self.assertTrue(any("primary_issue_error:" in g for g in partial_bundle["gaps"]), partial_bundle)
        self.assertTrue(any("children_pagination_incomplete:" in g for g in partial_bundle["gaps"]), partial_bundle)
        self.assertTrue(any("subtask_issue_error:" in g for g in partial_bundle["gaps"]), partial_bundle)

        rollup_client = MagicMock()
        rollup_client._status_map_error = None
        rollup_client.call.side_effect = [
            [],
            {"isLast": False, "issues": [{"id": "1", "key": "P-1", "fields": {"summary": "Partial"}}]},
        ]
        _, _, rollup_gaps = report_rollup.fetch_paginated_jql(rollup_client, "project = P")
        self.assertTrue(any("pagination_incomplete:" in g for g in rollup_gaps), rollup_gaps)


if __name__ == "__main__":
    unittest.main()
