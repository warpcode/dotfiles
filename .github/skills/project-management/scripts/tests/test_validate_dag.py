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
        self.assertEqual(res["critical_path"], ["101", "103", "104"])
        self.assertEqual(res["critical_path_points"], 4.0)

    def test_cycle_detection_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cyc.json"
            p.write_text(json.dumps([
                {"id": "A", "status": "OPEN", "depends_on": ["B"]},
                {"id": "B", "status": "OPEN", "depends_on": ["A"]},
            ]))
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                rc = validate_dag.main(["--input", str(p), "--json"])
            self.assertEqual(rc, 2)
            data = json.loads(out.getvalue())
            self.assertFalse(data["acyclic"])
            self.assertEqual(data["cycle_nodes"], ["A", "B"])

    def test_wont_do_blocker_and_oversized_warning(self):
        tickets = [
            {"id": "1", "status": "CLOSED (NOT PLANNED)", "points": 1.0, "depends_on": []},
            {"id": "2", "status": "OPEN", "points": 5.0, "depends_on": ["1", "999"]},
        ]
        res = validate_dag.analyze_dag(tickets)
        self.assertFalse(res["ok"])
        self.assertEqual(len(res["wont_do_blockers"]), 1)
        self.assertTrue(any("oversized_ticket" in w for w in res["warnings"]))
        self.assertTrue(any("unknown_dependency" in g for g in res["gaps"]))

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

    def test_duplicate_id_and_invalid_inputs_exit_one(self):
        bad_payloads = [
            [{"id": "1"}, {"id": "1"}],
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

    def test_self_test_passes(self):
        self.assertEqual(validate_dag.main(["--self-test"]), 0)


if __name__ == "__main__":
    unittest.main()
