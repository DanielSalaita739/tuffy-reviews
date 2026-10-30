"""Capture installed packages without importing application code or changing environments."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PROBE = """
import importlib.metadata as m, json, platform, sys
packages = [{"name": d.metadata["Name"], "version": d.version,
             "direct_url_install": d.read_text("direct_url.json") is not None}
            for d in m.distributions()]
print(json.dumps({"python": sys.version, "executable": sys.executable,
                  "platform": platform.platform(), "prefix": sys.prefix,
                  "packages": sorted(packages, key=lambda p: p["name"].lower())}))
"""


def run(command, cwd=ROOT):
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"{command!r} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def requirements(packages):
    lines = []
    for package in packages:
        name, version = package["name"], package["version"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
            raise ValueError(f"Unsupported package name: {name!r}")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.!+_-]*", version):
            raise ValueError(f"Unsupported version for {name}")
        lines.append(f"{name}=={version}")
    if not lines:
        raise ValueError("Empty inventory must not be treated as full scan coverage")
    return "\n".join(lines) + "\n"


def npm_scope(manifest, lock):
    groups = {key: manifest.get(key, {}) for key in
              ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")}
    locked = [key for key in lock.get("packages", {}) if key]
    present = any(groups.values()) or bool(locked) or bool(lock.get("dependencies"))
    return {"declared": groups, "locked_package_paths": locked,
            "status": "requires_npm_assessment" if present else "not_applicable_no_declared_or_locked_packages"}


def collect(python, scanner, root=ROOT):
    environment = json.loads(run([str(python), "-c", PROBE], cwd=root))
    manifests = {}
    for name in ("requirements.txt", "backend/requirements.txt", "backend/requirements-dev.txt",
                 "backend/requirements-lock.txt", "backend/requirements-nlp.txt",
                 "package.json", "package-lock.json", "tools/requirements-audit.txt",
                 "tools/requirements-security.txt"):
        path = root / name
        raw = path.read_bytes()
        manifests[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "content": raw.decode()}
    manifest = json.loads((root / "package.json").read_text())
    lock = json.loads((root / "package-lock.json").read_text())
    names = {p["name"].lower().replace("_", "-") for p in environment["packages"]}
    missing = [p for p in ("torch", "transformers", "sentencepiece", "protobuf") if p not in names]
    return {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": run(["git", "rev-parse", "HEAD"], cwd=root),
        "git_status": run(["git", "status", "--short"], cwd=root),
        "inventory_command": sys.argv,
        "target_environment": environment,
        "scanner_version": run([str(scanner), "-m", "pip_audit", "--version"], cwd=root),
        "scanner_packages": json.loads(run([str(scanner), "-c", PROBE], cwd=root)),
        "dependency_files": manifests,
        "npm": npm_scope(manifest, lock),
        "missing_nlp_packages_in_target": missing,
        "limitations": [
            "Only the explicitly selected environment is inventoried; other local, teammate and CI environments are not covered.",
            "Declared version ranges and lock files are not evidence of packages installed in other environments.",
            "Local/VCS/editable installations require separate provenance review; name/version scans cannot verify their contents.",
            "Inventory and dry-run setup checks are not vulnerability assessments."
        ],
        "assessment_status": "not_yet_scanned",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", required=True, type=Path, help="Target environment Python")
    parser.add_argument("--scanner-python", type=Path, default=ROOT / ".venv-audit/bin/python")
    parser.add_argument("--output", required=True, type=Path, help="New evidence directory (never overwritten)")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output directory already exists; choose a new dated directory")
    try:
        data = collect(args.python.absolute(), args.scanner_python.absolute())
        pinned = requirements(data["target_environment"]["packages"])
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / "inventory.json").write_text(json.dumps(data, indent=2) + "\n")
        (args.output / "installed-requirements.txt").write_text(pinned)
        print(f"Recorded {len(data['target_environment']['packages'])} installed packages in {args.output}")
        print(f"Missing NLP packages: {', '.join(data['missing_nlp_packages_in_target']) or 'none'}")
        print("Status: inventory complete for selected environment; vulnerability assessment not performed.")
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"Inventory failed (not a clean assessment): {exc}\n")


if __name__ == "__main__":
    main()
