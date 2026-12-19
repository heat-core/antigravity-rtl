import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.ws = self.base / "project with space"
        self.ws.mkdir()
        self.target = self.ws / ".agents/rules/antigravity-rtl.md"
        self.receipt = self.ws / ".agents/.antigravity-rtl/rollback.json"
        self.installed = (ROOT / "agent-rules/persian-rtl.md").read_bytes()

    def script(self, name, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / name), *args],
                              capture_output=True, text=True,
                              env={**os.environ, "HOME": str(self.base / "user"), "PYTHONDONTWRITEBYTECODE":"1"})

    def cli(self, command, *args, ok=True):
        r = self.script("rtl.py", command, "--workspace", str(self.ws), *args)
        self.assertEqual(r.returncode, 0 if ok else 2, (r.stdout, r.stderr))
        return r.stdout + r.stderr

    def put(self, data):
        self.target.parent.mkdir(parents=True, exist_ok=True)
        self.target.write_bytes(data)

    def test_clean_dry_run_and_status_do_not_write(self):
        self.cli("status")
        self.assertIn("Dry run", self.cli("install", "--dry-run"))
        self.cli("restore")
        self.assertEqual(list(self.ws.iterdir()), [])

    def test_install_idempotent_and_restore(self):
        self.cli("install")
        self.assertEqual(self.target.read_bytes(), self.installed)
        before = self.receipt.read_bytes()
        self.assertIn("already installed", self.cli("install"))
        self.assertEqual(before, self.receipt.read_bytes())
        self.assertIn("installed", self.cli("status"))
        self.cli("restore", "--dry-run")
        self.assertTrue(self.target.is_file())
        self.cli("restore")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.receipt.exists())
        self.assertFalse((self.base / "user").exists())
        self.cli("restore")

    def test_file_with_same_bytes_but_no_receipt_is_unmanaged(self):
        self.put(self.installed)
        self.cli("install", ok=False)
        self.cli("restore")
        self.assertTrue(self.target.exists())

    def test_foreign_file_left_in_place_by_default(self):
        raw = b"original\r\n\xff"
        self.put(raw)
        self.cli("install", ok=False)
        self.assertEqual(self.target.read_bytes(), raw)
        self.assertFalse(self.receipt.parent.exists())

    def test_replace_backup_and_restore_bytes_and_mode(self):
        raw = b"original\r\n\xff"
        self.put(raw)
        os.chmod(self.target, 0o640)
        self.cli("install", "--replace", "--dry-run")
        self.assertFalse(self.receipt.parent.exists())
        self.cli("install", "--replace")
        data = json.loads(self.receipt.read_text())
        self.assertEqual(base64.b64decode(data["original"]), raw)
        self.cli("restore")
        self.assertEqual(self.target.read_bytes(), raw)
        if os.name != "nt":
            self.assertEqual(self.target.stat().st_mode & 0o777, 0o640)

    def test_post_install_edit_never_overwritten(self):
        self.cli("install")
        self.put(b"user change")
        self.cli("restore", ok=False)
        self.cli("install", "--replace", ok=False)
        self.assertEqual(self.target.read_bytes(), b"user change")
        self.assertTrue(self.receipt.is_file())

    def test_corrupt_receipt_refused(self):
        self.cli("install")
        self.receipt.write_text("not json")
        self.cli("restore", ok=False)
        self.assertEqual(self.target.read_bytes(), self.installed)

    def test_backup_checksum_mismatch_fails_closed(self):
        self.put(b"old")
        self.cli("install", "--replace")
        data = json.loads(self.receipt.read_text())
        data["original"] = base64.b64encode(b"different").decode()
        self.receipt.write_text(json.dumps(data))
        self.cli("restore", ok=False)
        self.assertEqual(self.target.read_bytes(), self.installed)

    def test_resume_prepared_install(self):
        self.put(b"old")
        self.cli("install", "--replace")
        self.put(b"old")  # simulated interruption after saving receipt
        self.assertIn("finish interrupted", self.cli("install"))
        self.assertEqual(self.target.read_bytes(), self.installed)

    def test_resume_completed_restore(self):
        self.put(b"old")
        self.cli("install", "--replace")
        self.put(b"old")  # bytes restored, receipt cleanup still outstanding
        self.cli("restore")
        self.assertEqual(self.target.read_bytes(), b"old")
        self.assertFalse(self.receipt.exists())

    def test_other_files_untouched(self):
        self.put(b"old rule")
        sentinel = self.ws / "GEMINI.md"
        sentinel.write_bytes(b"mine")
        self.cli("install", "--replace")
        self.cli("restore")
        self.assertEqual(sentinel.read_bytes(), b"mine")
        self.assertFalse((self.base / "user/.gemini").exists())

    @unittest.skipIf(os.name == "nt", "creating symlinks depends on local Windows privileges")
    def test_symlink_refused(self):
        outside = self.base / "other"
        outside.mkdir()
        (self.ws / ".agents").symlink_to(outside, target_is_directory=True)
        self.cli("install", ok=False)
        self.assertEqual(list(outside.iterdir()), [])

    def test_size_limit(self):
        self.put(b"p" * (256 * 1024 + 1))
        self.cli("install", "--replace", ok=False)
        self.assertFalse(self.receipt.exists())

    def test_retired_core_entrypoint(self):
        self.assertEqual(self.script("install-permanent.py").returncode, 2)
        self.assertFalse((self.base / "user").exists())

    def test_probe_unrecognized_and_known_name_both_uncertified(self):
        (self.ws / "package.json").write_text('{"version":"test-engine"}')
        prod = self.ws / "product.json"
        prod.write_text('{"nameLong":"Something else"}')
        self.assertEqual(self.script("compat.py", "--app", str(self.ws)).returncode, 2)
        prod.write_text('{"nameLong":"Antigravity IDE","version":"test-only"}')
        r = self.script("compat.py", "--app", str(self.ws))
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stdout), {
            "product_name": "Antigravity IDE",
            "product_version": None,
            "workbench_version": "test-only",
            "package_version": "test-engine",
            "workbench_commit": None,
            "certified": False,
            "core_patch_allowed": False,
        })

    def test_probe_reports_official_ide_separately_from_engine(self):
        # Only the public identity keys observed in the official 2.10.0 bundle.
        (self.ws / "product.json").write_text(json.dumps({
            "nameLong": "Antigravity IDE", "ideVersion": "2.10.0",
            "version": "1.107.0", "commit": "e712547946e22d9e25f4b8d2c262da5f6862ac8b",
        }))
        (self.ws / "package.json").write_text('{"version":"1.107.0"}')
        r = self.script("compat.py", "--app", str(self.ws))
        self.assertEqual(r.returncode, 2)
        d = json.loads(r.stdout)
        self.assertEqual(d["product_version"], "2.10.0")
        self.assertEqual(d["workbench_version"], "1.107.0")
        self.assertEqual(d["package_version"], "1.107.0")
        self.assertEqual(d["workbench_commit"], "e712547946e22d9e25f4b8d2c262da5f6862ac8b")
        self.assertFalse(d["certified"])
        self.assertFalse(d["core_patch_allowed"])

    def test_generated_artifact_and_versions(self):
        self.assertEqual(self.script("build.py", "check").returncode, 0)
        r = self.script("rtl.py", "--version")
        self.assertEqual(r.stdout.strip(), json.loads((ROOT / "package.json").read_text())["version"])


if __name__ == "__main__":
    unittest.main()
