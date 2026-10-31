# Dependency inventory and vulnerability scanning — CC7.1

Owner: Allen Tarasyuk. Scope: known vulnerabilities in installed third-party packages.
This implements the inventory and setup card; the first vulnerability assessment is the next card.
It supports part of CC7.1, not full SOC 2 compliance. Elliot owns extension code-execution protections.

## Current scope and limitations

| Environment/component | Dependency source | Inventory/setup status |
| --- | --- | --- |
| Local backend and Python tests | `.venv`; `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/requirements-lock.txt` | Python 3.12.6; 22 installed distributions captured, including indirect packages and pip. Scanner dry run collected all 22. Not vulnerability-scanned. |
| Review analysis / NLP | `backend/requirements-nlp.txt` includes the backend requirements plus torch, transformers, sentencepiece, protobuf | These four packages are absent from the local `.venv`. No separate NLP virtual environment was found in this checkout. Obtain the teammate's actual interpreter/environment and inventory it separately; assessment coverage is incomplete until then. |
| Python CI jobs | `.github/workflows/ci.yml` installs backend requirements using Python 3.13 | No live CI environment inventoried. Version ranges may resolve differently than the local lock file. Capture inventory inside the actual CI job when adding CI scanning. |
| Extension / Node tests | `package.json`, `package-lock.json` | No third-party npm packages declared or locked. npm audit currently not applicable; Node runs built-in tests. Recheck if package files change. |
| Scanner tooling | `tools/requirements-audit.txt`, isolated `.venv-audit` | pip-audit 2.10.1 installed separately; scanner dependency inventory is recorded separately from application packages. |

Root `requirements.txt` is empty; do not use it as the assessment scope. SQLite is supplied through Python's standard library, not a pip package. Package scanning does not cover Python/Node/SQLite runtimes, OS components, model weights, extension source security, or malware. It cannot establish that local/VCS/editable code matches a public package release; review flagged direct-URL installations separately.

## Setup (macOS/Linux)

Run commands from the repository root. These commands do not install the scanner into the application environment:

```sh
python3 -m venv .venv-audit
.venv-audit/bin/python -m pip install -r tools/requirements-audit.txt
.venv-audit/bin/python -m pip_audit --version
```

On Windows, use `py` to create the environment and replace `bin/python` with `Scripts/python.exe` in commands and `--scanner-python` arguments. Network access is needed for installation and actual advisory queries.

## Capture installed dependencies

Choose a NEW dated directory for each environment and attempt. Existing directories are rejected to preserve previous evidence.

```sh
.venv/bin/python tools/dependency_inventory.py \
  --python .venv/bin/python \
  --output docs/security/evidence/2026-10-27-local-inventory
```

The inventory records the Git commit and dirty working-tree status, timestamp in UTC, target Python/platform, every installed distribution and version, dependency-file contents and hashes, npm scope, and scanner versions/packages. A dirty checkout is explicitly recorded; the commit alone does not describe uncommitted changes.

`installed-requirements.txt` contains the actual installed versions, including indirect dependencies. It is an assessment snapshot, not a replacement for application requirements. Do not regenerate it by resolving broad requirement ranges and claim it represents the existing environment.

For a teammate's NLP environment, run the same command on their machine or supply their actual Python interpreter path with `--python`, using a separate output directory. Do not substitute a backend-only inventory for an NLP inventory. Installing declared packages into a new environment would describe a new environment, not prove what the teammate currently runs.

## Verify setup without performing the vulnerability assessment

```sh
.venv/bin/python tools/run_dependency_scan.py \
  --inventory docs/security/evidence/2026-10-27-local-inventory \
  --output docs/security/evidence/2026-10-27-setup-check \
  --dry-run
```

This only verifies dependency collection. The saved status must be `setup_verified_not_scanned`, never a clean assessment. pip-audit may print “No known vulnerabilities found” even on a dry run; that line is NOT evidence of a vulnerability check. Use the recorded dry-run flag and status to interpret it correctly.

## Run the initial scan (next Jira card)

```sh
.venv/bin/python tools/run_dependency_scan.py \
  --inventory docs/security/evidence/2026-10-27-local-inventory \
  --output docs/security/evidence/2026-10-27-initial-scan
```

Capture a fresh inventory first if dependencies have changed. The wrapper invokes pip-audit with `--no-deps --disable-pip --strict` against the fully pinned snapshot: indirect packages are already included, and no packages are installed or updated by scanning. It saves the exact command, scanner version, snapshot hash, UTC times, return code, stdout/stderr and JSON report when available. It never uses `--fix`.

Interpret `status.json`:

- `no_known_vulnerabilities_detected`: completed with no reported known vulnerabilities within this snapshot's coverage.
- `vulnerabilities_found`: review all findings and available fixes; not a passing clean scan.
- `scan_incomplete`: execution failed, packages were skipped, the report was missing/invalid, or coverage was empty. Investigate and rerun; never call this clean.
- `setup_verified_not_scanned`: dry run only; vulnerability queries were not performed.

The wrapper returns nonzero for findings, incomplete scans, and setup failures. A clean package scan does not prove application security. Save reports even when they contain failures or findings. Do not update dependencies automatically; handle remediation and regression tests in the next cards.

If npm packages are later present, inventory them with `npm ls --all --json` in the actual environment, run `npm audit --json`, and retain outputs, command, time and exit status. Do not run `npm audit fix` as part of inventory/setup.

## Validation and evidence

```sh
.venv/bin/python -m unittest discover -s tests -p test_dependency_tools.py -v
```

Tests cover inclusion of indirect packages, rejecting empty/unsafe requirement snapshots, optional/locked npm packages, and distinguishing dry runs, findings, incomplete scans and clean results.

Initial evidence: `docs/security/evidence/2026-10-27-local-inventory/` and `docs/security/evidence/2026-10-27-setup-check/`.
Local date is October 27, 2026 (America/Los_Angeles); machine-readable timestamps are UTC and can show October 28.

Upload the inventory/setup summary and supporting evidence to your individual Google Doc while signed in. Repository files alone do not create Google Docs version-history contributions. Review file contents before sharing; inventory paths identify the local environment. No Google Doc has been updated by this setup.

Tool reference: https://github.com/pypa/pip-audit
