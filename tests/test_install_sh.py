import hashlib
import os
import subprocess
import tempfile
import unittest
import re
from pathlib import Path

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL_SH = os.path.join(REPO_ROOT, "install.sh")

class TestInstallShChecksumVerification(unittest.TestCase):
    """Test verify_checksum shell function in install.sh."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, "sample.sh")
        self.content = b"#!/bin/sh\necho 'hello world'\n"
        with open(self.test_file, "wb") as f:
            f.write(self.content)
        self.expected_hash = hashlib.sha256(self.content).hexdigest()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _run_verify_checksum(self, filepath, *expected_hashes):
        """Helper to invoke verify_checksum function within bash session sourcing install.sh."""
        hashes_str = " ".join(f'"{h}"' for h in expected_hashes)
        cmd = f'source "{INSTALL_SH}" && verify_checksum "{filepath}" {hashes_str}'
        res = subprocess.run(
            ["bash", "-c", cmd],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        return res

    def test_verify_checksum_valid(self):
        res = self._run_verify_checksum(self.test_file, self.expected_hash)
        self.assertEqual(res.returncode, 0, msg=f"Stderr: {res.stderr}")

    def test_verify_checksum_valid_uppercase(self):
        res = self._run_verify_checksum(self.test_file, self.expected_hash.upper())
        self.assertEqual(res.returncode, 0, msg=f"Stderr: {res.stderr}")

    def test_verify_checksum_multiple_hashes_one_matching(self):
        dummy_hash = "0" * 64
        res = self._run_verify_checksum(self.test_file, dummy_hash, self.expected_hash)
        self.assertEqual(res.returncode, 0, msg=f"Stderr: {res.stderr}")

    def test_verify_checksum_invalid(self):
        bad_hash = "a" * 64
        res = self._run_verify_checksum(self.test_file, bad_hash)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Integrity check failed", res.stderr)
        self.assertIn(self.expected_hash, res.stderr)

    def test_verify_checksum_nonexistent_file(self):
        non_existent = os.path.join(self.temp_dir, "does_not_exist.sh")
        res = self._run_verify_checksum(non_existent, self.expected_hash)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("file does not exist", res.stderr)

    def test_verify_checksum_no_tool(self):
        """Test fallback exhaust when no SHA-256 tool is available."""
        import shutil
        # Resolve bash binary before altering PATH
        bash_bin = shutil.which("bash")
        self.assertIsNotNone(bash_bin, "Failed to resolve bash binary")

        hashes_str = f'"{self.expected_hash}"'
        cmd = f'source "{INSTALL_SH}" && verify_checksum "{self.test_file}" {hashes_str}'

        # Run with empty PATH to simulate missing sha256sum, shasum, and openssl
        env = os.environ.copy()
        env["PATH"] = "/nonexistent"
        if "HOME" not in env:
            env["HOME"] = "/tmp"

        res = subprocess.run(
            [bash_bin, "-c", cmd],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            env=env
        )

        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Checksum verification failed: no SHA-256 tool available", res.stderr)

class TestInstallShDetectOS(unittest.TestCase):
    """Test detect_os and detect_linux_distro shell functions in install.sh."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _run_detect_os(self, ostype, termux_version=None, prefix=None, os_release_content=None):
        env = os.environ.copy()
        env["OSTYPE"] = ostype
        if termux_version is not None:
            env["TERMUX_VERSION"] = termux_version
        else:
            env.pop("TERMUX_VERSION", None)

        if prefix is not None:
            env["PREFIX"] = prefix
        else:
            env.pop("PREFIX", None)

        os_release_path = os.path.join(self.temp_dir, "os-release")
        if os_release_content is not None:
            with open(os_release_path, "w") as f:
                f.write(os_release_content)
            env["OS_RELEASE_PATH"] = os_release_path

        cmd = f'source "{INSTALL_SH}" && detect_os'
        res = subprocess.run(
            ["bash", "-c", cmd],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            env=env,
        )
        return res

    def _run_detect_linux_distro(self, os_release_content=None, file_path=None):
        if file_path is None:
            os_release_path = os.path.join(self.temp_dir, "os-release")
            if os_release_content is not None:
                with open(os_release_path, "w") as f:
                    f.write(os_release_content)
            file_arg = f'"{os_release_path}"'
        else:
            file_arg = f'"{file_path}"'

        cmd = f'source "{INSTALL_SH}" && detect_linux_distro {file_arg}'
        res = subprocess.run(
            ["bash", "-c", cmd],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        return res

    def test_detect_os_macos(self):
        res = self._run_detect_os("darwin20.0")
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "macos")

    def test_detect_os_termux(self):
        prefix_dir = os.path.join(self.temp_dir, "usr")
        os.makedirs(prefix_dir, exist_ok=True)
        res = self._run_detect_os("linux-gnu", termux_version="0.118", prefix=prefix_dir)
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "termux")

    def test_detect_os_unknown(self):
        res = self._run_detect_os("freebsd12.0")
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "unknown")

    def test_detect_linux_distro_ubuntu(self):
        res = self._run_detect_linux_distro('ID=ubuntu\nNAME="Ubuntu"')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "debian")

    def test_detect_linux_distro_debian(self):
        res = self._run_detect_linux_distro('ID="debian"\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "debian")

    def test_detect_linux_distro_fedora(self):
        res = self._run_detect_linux_distro('ID=fedora\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "fedora")

    def test_detect_linux_distro_arch(self):
        res = self._run_detect_linux_distro('ID=arch\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "arch")

    def test_detect_linux_distro_generic(self):
        res = self._run_detect_linux_distro('ID=alpine\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "linux")

    def test_detect_linux_distro_missing_file(self):
        res = self._run_detect_linux_distro(file_path=os.path.join(self.temp_dir, "nonexistent"))
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "linux")

    def test_detect_os_linux_delegates_to_distro(self):
        res = self._run_detect_os("linux-gnu", os_release_content='ID=fedora\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "fedora")

    def test_detect_os_linux_debian(self):
        res = self._run_detect_os("linux-gnu", os_release_content='ID=ubuntu\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "debian")

    def test_detect_os_linux_arch(self):
        res = self._run_detect_os("linux-gnu", os_release_content='ID=arch\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "arch")

    def test_detect_os_linux_generic(self):
        res = self._run_detect_os("linux-gnu", os_release_content='ID=gentoo\n')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip(), "linux")


class TestInstallShSecurity(unittest.TestCase):
    def setUp(self):
        self.install_sh_path = Path(__file__).parent.parent / "install.sh"
        self.content = self.install_sh_path.read_text()

    def test_no_unverified_curl_pipe_to_shell(self):
        # Check for unverified curl piping patterns like `curl ... | sh` or `curl ... | bash`
        unverified_pipe_pattern = re.compile(r"curl\s+[^|\n]+\|\s*(sh|bash|zsh)")
        matches = unverified_pipe_pattern.findall(self.content)

        self.assertEqual(
            len(matches),
            0,
            f"Found unverified curl pipe to shell in install.sh: {matches}"
        )

    def test_download_verification_and_execution_handling(self):
        # Verify temporary file usage with non-empty check (-s)
        self.assertIn("mktemp -t mise-bootstrap-XXXXXX.sh", self.content)
        self.assertIn("[[ -s \"${mise_install_script}\" ]]", self.content)

        # Verify error handling on script execution failure
        self.assertIn("if ! sh \"${mise_install_script}\"; then", self.content)

    def test_chezmoi_wiring(self):
        # Verify that chezmoi execution only happens if verify_checksum succeeds
        self.assertIn('if verify_checksum "${chezmoi_install_script}" ${expected_chezmoi_sha256}; then', self.content)
        self.assertIn('if ! sh "${chezmoi_install_script}" -b "${HOME}/.local/bin"; then', self.content)
        self.assertIn('err "Failed integrity check for chezmoi installer"', self.content)

    def test_homebrew_wiring(self):
        # Verify Homebrew installation temporary file usage and integrity check
        self.assertIn("mktemp -t homebrew-bootstrap-XXXXXX.sh", self.content)
        self.assertIn('[[ -s "${brew_install_script}" ]]', self.content)
        self.assertIn('if verify_checksum "${brew_install_script}" ${expected_brew_sha256}; then', self.content)
        self.assertIn('if ! /bin/bash "${brew_install_script}"; then', self.content)
        self.assertIn('err "Failed integrity check for Homebrew installer"', self.content)

    def test_mise_wiring(self):
        # Verify that mise execution only happens if verify_checksum succeeds
        self.assertIn('if verify_checksum "${mise_install_script}" ${expected_mise_sha256}; then', self.content)
        self.assertIn('if ! sh "${mise_install_script}"; then', self.content)
        self.assertIn('err "Failed integrity check for mise installer"', self.content)

    def test_install_skills_wiring(self):
        self.assertIn("SKIP_SKILLS_INSTALL=1 chezmoi", self.content)
        self.assertIn("install_skills", self.content)
        mise_pos = self.content.index('"${mise_bin}" install')
        skills_pos = self.content.index("  install_skills\n")
        self.assertGreater(skills_pos, mise_pos, "install_skills must run after mise install")


class TestInstallSkills(unittest.TestCase):
    """Test install_skills helper in install.sh using isolated HOME and stub CLIs."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.home_dir = Path(self.temp_dir) / "home"
        self.bin_dir = Path(self.temp_dir) / "bin"
        self.target_dir = Path(self.temp_dir) / "target_skills"
        self.log_file = Path(self.temp_dir) / "calls.log"
        self.home_dir.mkdir(parents=True)
        self.bin_dir.mkdir(parents=True)
        self.target_dir.mkdir(parents=True)
        (self.target_dir / "keep-me.txt").write_text("preserve", encoding="utf-8")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _write_stub(self, name: str, exit_code: int = 0) -> None:
        stub = self.bin_dir / name
        stub.write_text(
            f'#!/bin/bash\nprintf "{name}: %s\\n" "$*" >> "{self.log_file}"\nexit {exit_code}\n',
            encoding="utf-8",
        )
        stub.chmod(0o755)

    def _run_install_skills(self, path_override: str, repo_arg: str = "") -> subprocess.CompletedProcess:
        import shutil
        bash_bin = shutil.which("bash")
        self.assertIsNotNone(bash_bin)
        env = os.environ.copy()
        env["HOME"] = str(self.home_dir)
        env["PATH"] = path_override
        arg = f' "{repo_arg}"' if repo_arg else ""
        return subprocess.run(
            [bash_bin, "-c", f'source "{INSTALL_SH}" && install_skills{arg}'],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_skips_when_neither_skills_nor_npx_available(self):
        agents_link = self.home_dir / ".agents" / "skills"
        agents_link.parent.mkdir(parents=True)
        agents_link.symlink_to(self.target_dir)

        res = self._run_install_skills("/bin:/usr/bin")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("Skipping skills installation", res.stdout)
        self.assertTrue(agents_link.is_symlink(), "Must not remove symlink when no CLI is available")

    def test_prefers_skills_binary_and_safely_unlinks_legacy_symlinks(self):
        self._write_stub("skills", 0)
        self._write_stub("npx", 0)
        agents_link = self.home_dir / ".agents" / "skills"
        gemini_link = self.home_dir / ".gemini" / "config" / "skills"
        agents_link.parent.mkdir(parents=True)
        gemini_link.parent.mkdir(parents=True)
        agents_link.symlink_to(self.target_dir)
        gemini_link.symlink_to(self.target_dir)

        res = self._run_install_skills(f"{self.bin_dir}:/bin:/usr/bin")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertFalse(agents_link.exists() or agents_link.is_symlink())
        self.assertFalse(gemini_link.exists() or gemini_link.is_symlink())
        self.assertTrue((self.target_dir / "keep-me.txt").is_file(), "Must not delete symlink target contents")

        log = self.log_file.read_text(encoding="utf-8")
        self.assertIn("skills: add warpcode/cloakai --skill * --agent antigravity", log)
        self.assertIn("--global --yes", log)
        self.assertNotIn("npx:", log)

    def test_falls_back_to_npx_and_includes_hermes_when_present(self):
        self._write_stub("npx", 0)
        (self.home_dir / ".hermes").mkdir(parents=True)

        res = self._run_install_skills(f"{self.bin_dir}:/bin:/usr/bin")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        log = self.log_file.read_text(encoding="utf-8")
        self.assertIn("npx: --yes skills add warpcode/cloakai --skill * --agent", log)
        self.assertIn("hermes-agent", log)

    def test_warns_without_aborting_on_failure_and_keeps_real_dir(self):
        self._write_stub("skills", 1)
        real_skills_dir = self.home_dir / ".agents" / "skills"
        real_skills_dir.mkdir(parents=True)
        marker = real_skills_dir / "existing-skill.txt"
        marker.write_text("keep", encoding="utf-8")

        res = self._run_install_skills(f"{self.bin_dir}:/bin:/usr/bin")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("skills install from warpcode/cloakai failed", res.stderr)
        self.assertTrue(marker.is_file(), "Must not remove real skills directory")


if __name__ == "__main__":
    unittest.main()
