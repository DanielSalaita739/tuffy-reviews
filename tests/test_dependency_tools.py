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
