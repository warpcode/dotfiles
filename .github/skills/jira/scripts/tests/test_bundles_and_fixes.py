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
from jira.client import get_status_map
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


if __name__ == "__main__":
    unittest.main()
