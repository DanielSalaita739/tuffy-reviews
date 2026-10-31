"""Scan a captured inventory; preserve reports, logs, timestamps and exit status."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def normalized_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def snapshot_packages(text):
    expected = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9.!+_-]*)", line)
        if not match or normalized_name(match[1]) in expected:
            raise ValueError("Inventory must contain unique, pinned package==version lines")
        expected[normalized_name(match[1])] = match[2]
    if not expected:
        raise ValueError("Empty inventory is not a complete scan")
    return expected


def classify(code, report, dry_run, expected=None):
    if dry_run:
        return "setup_verified_not_scanned" if code == 0 else "setup_failed"
    if code not in (0, 1) or not isinstance(report, dict):
        return "scan_incomplete"
    deps = report.get("dependencies")
    if not isinstance(deps, list) or not deps or any(not isinstance(p, dict) or "skip_reason" in p or not isinstance(p.get("vulns"), list) for p in deps):
        return "scan_incomplete"
    if expected is not None:
        actual = {}
        for package in deps:
            if not isinstance(package.get("name"), str) or not isinstance(package.get("version"), str):
                return "scan_incomplete"
            name = normalized_name(package["name"])
            if name in actual:
                return "scan_incomplete"
            actual[name] = package["version"]
        if actual != expected:
            return "scan_incomplete"
    if any(p.get("vulns") for p in deps):
        return "vulnerabilities_found"
    return "no_known_vulnerabilities_detected" if code == 0 else "scan_incomplete"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New directory for this attempt")
    parser.add_argument("--scanner-python", type=Path, default=ROOT / ".venv-audit/bin/python")
    parser.add_argument("--dry-run", action="store_true", help="Collect dependencies only; no vulnerability queries")
    args = parser.parse_args()
    pinned = args.inventory / "installed-requirements.txt"
    if not pinned.is_file() or not pinned.read_text().strip():
        parser.error("A nonempty installed-requirements.txt inventory is required")
    try:
        expected = snapshot_packages(pinned.read_text())
    except ValueError as exc:
        parser.error(str(exc))
    if args.output.exists():
        parser.error("Output directory already exists; choose a new dated directory")
    output = args.output.absolute()
    output.mkdir(parents=True)
    command = [str(args.scanner_python.absolute()), "-m", "pip_audit",
               "-r", str(pinned.absolute()), "--no-deps", "--disable-pip", "--strict",
               "--progress-spinner", "off", "--format", "json", "--output", str(output / "report.json")]
    if args.dry_run:
        command.append("--dry-run")
    result = {"started_at_utc": datetime.now(timezone.utc).isoformat(), "command": command,
              "inventory_sha256": hashlib.sha256(pinned.read_bytes()).hexdigest(),
              "dry_run": args.dry_run}
    try:
        version = subprocess.run([str(args.scanner_python.absolute()), "-m", "pip_audit", "--version"],
                                 capture_output=True, text=True, timeout=30, check=True)
        result["scanner_version"] = version.stdout.strip()
        proc = subprocess.run(command, capture_output=True, text=True, timeout=600)
        result["exit_code"] = proc.returncode
        (output / "stdout.log").write_text(proc.stdout)
        (output / "stderr.log").write_text(proc.stderr)
        try:
            report = json.loads((output / "report.json").read_text())
        except (OSError, ValueError):
            report = None
        result["status"] = classify(proc.returncode, report, args.dry_run, expected)
    except (OSError, subprocess.SubprocessError) as exc:
        result.update(status="scan_incomplete", error=str(exc), exit_code=None)
    result["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    (output / "status.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"])
    return 0 if result["status"] in ("setup_verified_not_scanned", "no_known_vulnerabilities_detected") else 1


if __name__ == "__main__":
    sys.exit(main())
