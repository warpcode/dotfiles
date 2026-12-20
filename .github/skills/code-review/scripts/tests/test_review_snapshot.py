"""Unit tests for review_snapshot.py."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import review_snapshot  # noqa: E402


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


class TestReviewSnapshot(unittest.TestCase):
    def test_diff_file_tags_artifacts_and_escalation(self) -> None:
        diff = "\n".join(
            [
                "diff --git a/src/auth/session.py b/src/auth/session.py",
                "--- a/src/auth/session.py",
                "+++ b/src/auth/session.py",
                "@@ -1,2 +1,5 @@",
                " def check(tok):",
                "+    breakpoint()",
                "+    if jwt.decode(tok):",
                "+        return True",
                "     return False",
                "diff --git a/migrations/002_idx.sql b/migrations/002_idx.sql",
                "new file mode 100644",
                "--- /dev/null",
                "+++ b/migrations/002_idx.sql",
                "@@ -0,0 +1,2 @@",
                "+ALTER TABLE users ADD COLUMN role text;",
                "+<<<<<<< HEAD",
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / "pr.diff"
            patch.write_text(diff + "\n", encoding="utf-8")
            out_dir = Path(tmp) / "bundle"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "review_snapshot.py"), "--diff-file", str(patch), "--out", str(out_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            compact = json.loads(res.stdout)
            self.assertEqual(compact["mode_recommendation"], "full")
            self.assertIn("surface_tag:auth", compact["escalation_reasons"])
            self.assertIn("surface_tag:db-migration", compact["escalation_reasons"])
            self.assertIn("D3", compact["activated_domains"])
            self.assertIn("D5", compact["activated_domains"])
            self.assertTrue(Path(compact["written"]["snapshot"]).is_file())
            self.assertTrue(Path(compact["written"]["diff"]).is_file())

            full = json.loads(Path(compact["written"]["snapshot"]).read_text(encoding="utf-8"))
            kinds = {h["kind"] for h in full["artifact_hits"]}
            self.assertIn("python_breakpoint", kinds)
            self.assertIn("conflict_marker", kinds)
            self.assertTrue(any("diff-file" in g for g in full["gaps"]))

    def test_test_only_diff_escalates_to_full(self) -> None:
        diff = "\n".join(
            [
                "diff --git a/tests/test_math.py b/tests/test_math.py",
                "--- a/tests/test_math.py",
                "+++ b/tests/test_math.py",
                "@@ -1,2 +1,3 @@",
                " def test_add():",
                "+    assert 1 + 1 == 2",
                "     pass",
            ]
        )
        snap = review_snapshot.build_snapshot(
            diff_text=diff,
            target_info={"kind": "test", "label": "t"},
            requested_mode="standard",
            git_checks={"blob_identical_to_base": [], "same_path_exists_on_base": [], "self_reverting_paths": []},
            emptied_from_git=[],
            gaps=[],
        )
        self.assertTrue(snap["summary"]["test_only_diff"])
        self.assertEqual(snap["mode_recommendation"], "full")
        self.assertIn("test_only_diff", snap["escalation_reasons"])

    def test_git_history_checks_in_temp_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _git(repo, "init", "-b", "main")
            _git(repo, "config", "user.email", "test@example.com")
            _git(repo, "config", "user.name", "Test")
            (repo / "keep.py").write_text("x = 1\n", encoding="utf-8")
            (repo / "shrink.py").write_text("".join(f"line_{i} = {i}\n" for i in range(20)), encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "base")

            _git(repo, "checkout", "-b", "feat")
            # Self-reverting change on keep.py
            (repo / "keep.py").write_text("x = 2\n", encoding="utf-8")
            _git(repo, "commit", "-am", "change keep")
            (repo / "keep.py").write_text("x = 1\n", encoding="utf-8")
            _git(repo, "commit", "-am", "revert keep")
            # Emptied file
            (repo / "shrink.py").write_text("", encoding="utf-8")
            _git(repo, "commit", "-am", "empty shrink")

            # Also add dup.py on main after branching to simulate same-path both-sides add
            _git(repo, "checkout", "main")
            (repo / "dup.py").write_text("from_main = True\n", encoding="utf-8")
            _git(repo, "add", "dup.py")
            _git(repo, "commit", "-m", "add dup on main")

            _git(repo, "checkout", "feat")
            (repo / "dup.py").write_text("from_feat = True\n", encoding="utf-8")
            _git(repo, "add", "dup.py")
            _git(repo, "commit", "-m", "add dup on feat")

            res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "review_snapshot.py"),
                    "--repo-dir",
                    str(repo),
                    "--base",
                    "main",
                    "--head",
                    "feat",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            snap = json.loads(res.stdout)
            self.assertIn("keep.py", snap["git_checks"]["self_reverting_paths"])
            self.assertIn("dup.py", snap["git_checks"]["same_path_exists_on_base"])
            emptied_paths = {e["path"] for e in snap["emptied_or_shrunk"]}
            self.assertIn("shrink.py", emptied_paths)
            self.assertIn("emptied_or_shrunk", snap["escalation_reasons"])

    def test_markdown_and_self_test(self) -> None:
        res = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "review_snapshot.py"), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("SELF-TEST PASS", res.stdout)

        snap = review_snapshot.build_snapshot(
            diff_text="diff --git a/README.md b/README.md\n--- a/README.md\n+++ b/README.md\n@@ -1 +1 @@\n-old\n+new\n",
            target_info={"kind": "local", "label": "wt"},
            requested_mode="quick",
            git_checks={"blob_identical_to_base": [], "same_path_exists_on_base": [], "self_reverting_paths": []},
            emptied_from_git=[],
            gaps=[],
        )
        md = review_snapshot.render_markdown(snap)
        self.assertIn("# Review Snapshot", md)
        self.assertIn("`README.md`", md)


if __name__ == "__main__":
    unittest.main()
