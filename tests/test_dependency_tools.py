"""Guard against false clean results and unsafe/incomplete inventories."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inventory = load("dependency_inventory")
scan = load("run_dependency_scan")


class DependencyToolsTests(unittest.TestCase):
    def test_inventory_includes_indirect_packages(self):
        self.assertEqual(inventory.requirements([
            {"name": "fastapi", "version": "0.141.1"},
            {"name": "starlette", "version": "1.6.0"}]),
            "fastapi==0.141.1\nstarlette==1.6.0\n")

    def test_empty_inventory_rejected(self):
        with self.assertRaises(ValueError):
            inventory.requirements([])

    def test_requirement_injection_rejected(self):
        with self.assertRaises(ValueError):
            inventory.requirements([{"name": "x", "version": "1\n--index-url bad"}])

    def test_npm_optional_or_locked_packages_are_in_scope(self):
        for manifest, lock in [({"optionalDependencies": {"x": "1"}}, {}),
                               ({}, {"packages": {"": {}, "node_modules/x": {}}})]:
            self.assertEqual(inventory.npm_scope(manifest, lock)["status"], "requires_npm_assessment")
        self.assertTrue(inventory.npm_scope({}, {"packages": {"": {}}})["status"].startswith("not_applicable"))

    def test_dry_run_is_never_clean_scan(self):
        self.assertEqual(scan.classify(0, None, True), "setup_verified_not_scanned")

    def test_skipped_missing_empty_or_failed_reports_are_incomplete(self):
        for code, report in [(0, None), (0, {}), (0, {"dependencies": []}),
                              (0, {"dependencies": [{"skip_reason": "unavailable"}]}),
                              (2, {"dependencies": [{"vulns": []}]}),
                              (1, {"dependencies": [{"vulns": []}]})]:
            self.assertEqual(scan.classify(code, report, False), "scan_incomplete")

    def test_findings_and_clean_are_distinguished(self):
        self.assertEqual(scan.classify(1, {"dependencies": [{"vulns": [{"id": "test"}]}]}, False),
                         "vulnerabilities_found")
        self.assertEqual(scan.classify(0, {"dependencies": [{"vulns": []}]}, False),
                         "no_known_vulnerabilities_detected")

    def test_report_must_cover_exact_inventory(self):
        expected = {"demo-package": "1.0"}
        self.assertEqual(scan.classify(0, {"dependencies": [
            {"name": "Demo_Package", "version": "1.0", "vulns": []}]}, False, expected),
            "no_known_vulnerabilities_detected")
        for packages in [[], [{"name": "other", "version": "1.0", "vulns": []}],
                         [{"name": "demo-package", "version": "2.0", "vulns": []}],
                         [{"name": "demo-package", "version": "1.0", "vulns": []}] * 2]:
            self.assertEqual(scan.classify(0, {"dependencies": packages}, False, expected),
                             "scan_incomplete")

    def test_snapshot_rejects_options_and_duplicates(self):
        for text in ["", "demo>=1", "--index-url https://example.invalid", "demo==1\nDemo==1\n"]:
            with self.assertRaises(ValueError):
                scan.snapshot_packages(text)

    def test_command_exit_and_saved_evidence(self):
        import json
        import subprocess
        import tempfile
        from unittest.mock import patch

        clean = {"dependencies": [{"name": "demo", "version": "1.0", "vulns": []}]}
        findings = {"dependencies": [{"name": "demo", "version": "1.0", "vulns": [{"id": "TEST-1"}]}]}
        cases = [(0, clean, 0, "no_known_vulnerabilities_detected"),
                 (1, findings, 1, "vulnerabilities_found"),
                 (2, None, 1, "scan_incomplete"),
                 (0, "invalid JSON", 1, "scan_incomplete"),
                 (0, {"dependencies": [{"name": "demo", "skip_reason": "unavailable"}]}, 1, "scan_incomplete"),
                 (0, {"dependencies": [{"name": "other", "version": "1.0", "vulns": []}]}, 1, "scan_incomplete")]
        for code, report, expected_exit, expected_status in cases:
            with self.subTest(status=expected_status, report=report), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "installed-requirements.txt").write_text("demo==1.0\n")
                output = root / "scan"

                def run(command, **kwargs):
                    if "--version" in command:
                        return subprocess.CompletedProcess(command, 0, "pip-audit test", "")
                    if report is not None:
                        (output / "report.json").write_text(report if isinstance(report, str) else json.dumps(report))
                    return subprocess.CompletedProcess(command, code, "scanner output", "scanner diagnostic")

                with patch.object(scan.sys, "argv", ["scan", "--inventory", str(root), "--output", str(output)]), \
                     patch.object(scan.subprocess, "run", side_effect=run):
                    self.assertEqual(scan.main(), expected_exit)
                status = json.loads((output / "status.json").read_text())
                self.assertEqual(status["status"], expected_status)
                self.assertEqual(status["exit_code"], code)
                self.assertIn("inventory_sha256", status)
                self.assertIn("finished_at_utc", status)
                self.assertEqual((output / "stderr.log").read_text(), "scanner diagnostic")

    def test_scanner_launch_failure_is_recorded(self):
        import json
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "installed-requirements.txt").write_text("demo==1.0\n")
            output = root / "scan"
            with patch.object(scan.sys, "argv", ["scan", "--inventory", str(root), "--output", str(output)]), \
                 patch.object(scan.subprocess, "run", side_effect=OSError("scanner unavailable")):
                self.assertEqual(scan.main(), 1)
            status = json.loads((output / "status.json").read_text())
            self.assertEqual(status["status"], "scan_incomplete")
            self.assertIn("scanner unavailable", status["error"])
