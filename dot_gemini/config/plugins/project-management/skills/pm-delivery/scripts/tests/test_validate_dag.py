import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import validate_dag


class TestValidateDag(unittest.TestCase):
    def test_acyclic_frontier_and_critical_path(self):
        tickets = [
            {"id": "101", "status": "OPEN", "points": 1.0, "depends_on": []},
            {"id": "102", "status": "OPEN", "points": 1.0, "depends_on": []},
            {"id": "103", "status": "OPEN", "points": 2.0, "depends_on": ["101"]},
            {"id": "104", "status": "OPEN", "points": 1.0, "depends_on": ["102", "103"]},
        ]
        res = validate_dag.analyze_dag(tickets)
        self.assertTrue(res["ok"])
        self.assertEqual(res["ready_frontier"], ["101", "102"])
        self.assertEqual(res["in_progress"], [])
        self.assertEqual(res["critical_path"], ["101", "103", "104"])
        self.assertEqual(res["critical_path_points"], 4.0)
        self.assertEqual(res["status_summary"]["OPEN"], {"count": 4, "points": 5.0})

    def test_blocked_and_in_progress_excluded_from_ready_frontier(self):
        tickets = [
            {"id": "1", "status": "DONE", "points": 1.0, "depends_on": []},
            {"id": "2", "status": "IN_PROGRESS", "points": 2.0, "depends_on": ["1"]},
            {"id": "3", "status": "BLOCKED", "points": 1.0, "depends_on": []},
            {"id": "4", "status": "READY", "points": 1.0, "depends_on": ["1"]},
        ]
        res = validate_dag.analyze_dag(tickets)
        self.assertTrue(res["ok"])
        self.assertEqual(res["ready_frontier"], ["4"])
        self.assertEqual(res["in_progress"], ["2"])
        self.assertEqual(
            res["blocked"],
            [{"id": "3", "waiting_on": [], "reason": "external_status_blocked"}],
        )

    def test_sequencing_breach_on_done_and_in_progress_exits_two(self):
        tickets = [
            {"id": "101", "status": "OPEN", "points": 2.0, "depends_on": []},
            {"id": "102", "status": "DONE", "points": 1.0, "depends_on": ["101"]},
            {"id": "103", "status": "IN_PROGRESS", "points": 1.0, "depends_on": ["101"]},
        ]
        with patch("sys.stdin", io.StringIO(json.dumps({"tickets": tickets}))):
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                rc = validate_dag.main(["--json"])
        self.assertEqual(rc, 2)
        data = json.loads(out.getvalue())
        self.assertFalse(data["ok"])
        self.assertEqual(len(data["sequencing_breaches"]), 2)
        breached = {(b["ticket"], b["upstream"]) for b in data["sequencing_breaches"]}
        self.assertEqual(breached, {("102", "101"), ("103", "101")})

    def test_cycle_detection_exits_two_and_text_output_reports_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cyc.json"
            p.write_text(json.dumps([
                {"id": "A", "status": "OPEN", "points": 1.0, "depends_on": ["B"]},
                {"id": "B", "status": "OPEN", "points": 1.0, "depends_on": ["A"]},
            ]))
            with patch("sys.stdout", new_callable=io.StringIO) as out_json:
                rc_json = validate_dag.main(["--input", str(p), "--json"])
            self.assertEqual(rc_json, 2)
            data = json.loads(out_json.getvalue())
            self.assertFalse(data["acyclic"])
            self.assertEqual(data["cycle_nodes"], ["A", "B"])

            with patch("sys.stdout", new_callable=io.StringIO) as out_text:
                rc_text = validate_dag.main(["--input", str(p)])
            self.assertEqual(rc_text, 2)
            self.assertIn("CYCLE: A, B", out_text.getvalue())

    def test_self_loop_detected_as_cycle_and_gap(self):
        res = validate_dag.analyze_dag([
            {"id": "10", "status": "OPEN", "points": 1.0, "depends_on": ["10"]},
        ])
        self.assertFalse(res["ok"])
        self.assertFalse(res["acyclic"])
        self.assertEqual(res["cycle_nodes"], ["10"])
        self.assertTrue(any(g.startswith("self_loop:") for g in res["gaps"]))

    def test_wont_do_blocker_excluded_from_critical_path_and_printed_in_text(self):
        tickets = [
            {"id": "1", "status": "CLOSED (NOT PLANNED)", "points": 1.0, "depends_on": []},
            {"id": "2", "status": "OPEN", "points": 5.0, "depends_on": ["1", "999"]},
        ]
        res = validate_dag.analyze_dag(tickets)
        self.assertFalse(res["ok"])
        self.assertEqual(len(res["wont_do_blockers"]), 1)
        self.assertEqual(res["critical_path"], [])
        self.assertEqual(res["critical_path_points"], 0.0)
        self.assertTrue(any("oversized_ticket" in w for w in res["warnings"]))
        self.assertTrue(any("unknown_dependency" in g for g in res["gaps"]))

        with patch("sys.stdin", io.StringIO(json.dumps(tickets))):
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                rc = validate_dag.main([])
        self.assertEqual(rc, 2)
        text = out.getvalue()
        self.assertIn("WONT_DO_BLOCKER: 2 blocked by 1", text)
        self.assertIn("GAP: unknown_dependency", text)

    def test_custom_max_points_scale(self):
        tickets = [
            {"id": "1", "status": "OPEN", "points": 5.0, "depends_on": []},
            {"id": "2", "status": "OPEN", "points": 8.0, "depends_on": ["1"]},
        ]
        res = validate_dag.analyze_dag(tickets, max_points=5.0)
        self.assertTrue(res["ok"])
        self.assertEqual(res["max_points"], 5.0)
        self.assertEqual(len(res["warnings"]), 1)
        self.assertIn("oversized_ticket: 2", res["warnings"][0])

    def test_missing_points_and_status_emit_explicit_warnings_no_fabricated_points(self):
        tickets = [
            {"id": " 101 ", "depends_on": []},
            {"id": "102", "status": "WEIRD", "points": 2.0, "depends_on": ["101", " 101"]},
        ]
        res = validate_dag.analyze_dag(tickets)
        self.assertTrue(res["ok"])
        self.assertEqual(res["ready_frontier"], ["101"])
        self.assertEqual(res["blocked"], [{"id": "102", "waiting_on": ["101"], "reason": "upstream_dependencies"}])
        self.assertEqual(res["critical_path_points"], 2.0)
        self.assertEqual(res["status_summary"]["unestimated_tickets"], ["101"])
        self.assertTrue(any("missing_points: 101" in w for w in res["warnings"]))
        self.assertTrue(any("missing_status: 101" in w for w in res["warnings"]))
        self.assertTrue(any("unknown_status: 102" in w for w in res["warnings"]))

    def test_unknown_dependency_alone_fails_and_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "gap.json"
            p.write_text(json.dumps([
                {"id": 0, "status": "OPEN", "points": 1.0, "depends_on": ["999"]},
            ]))
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                rc = validate_dag.main(["--input", str(p), "--json"])
            self.assertEqual(rc, 2)
            data = json.loads(out.getvalue())
            self.assertFalse(data["ok"])
            self.assertEqual(data["ticket_count"], 1)
            self.assertTrue(any("unknown_dependency" in g for g in data["gaps"]))

    def test_empty_ticket_list_passes(self):
        res = validate_dag.analyze_dag([])
        self.assertTrue(res["ok"])
        self.assertEqual(res["ticket_count"], 0)
        self.assertEqual(res["ready_frontier"], [])
        self.assertEqual(res["critical_path"], [])

    def test_duplicate_id_and_invalid_inputs_exit_one(self):
        bad_payloads = [
            [{"id": "1"}, {"id": "1"}],
            [{"id": "1"}, {"id": " 1 "}],
            [{"id": "1", "points": True}],
            '[{"id": "1", "points": NaN}]',
            [{"id": "1", "depends_on": "101"}],
            [{"id": "1", "status": 123}],
            [{"id": ["1"]}],
            [{"id": {"a": 1}}],
            [{"id": 1.5}],
            [{"id": "1", "depends_on": [1.5]}],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for idx, payload in enumerate(bad_payloads):
                p = Path(tmp) / f"bad_{idx}.json"
                p.write_text(payload if isinstance(payload, str) else json.dumps(payload))
                with patch("sys.stderr", new_callable=io.StringIO):
                    rc = validate_dag.main(["--input", str(p)])
                self.assertEqual(rc, 1, payload)

            bad_utf8 = Path(tmp) / "bad_bytes.json"
            bad_utf8.write_bytes(b"\xff\xfe[")
            with patch("sys.stderr", new_callable=io.StringIO):
                rc_bytes = validate_dag.main(["--input", str(bad_utf8)])
            self.assertEqual(rc_bytes, 1)

        with patch("sys.stdin", io.StringIO("[]")), patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(validate_dag.main(["--max-points", "0"]), 1)

    def test_self_test_passes(self):
        self.assertEqual(validate_dag.main(["--self-test"]), 0)


if __name__ == "__main__":
    unittest.main()
