# Dependency vulnerability scanning in CI

The **Dependency Vulnerability Scan** job in `Tuffy Reviews CI` runs on pull requests targeting `main` and pushes to `main`.

## Scope and behavior

- Uses Python 3.13 on Ubuntu and creates separate backend/test and scanner environments.
- Installs the backend/test requirements and security minimums, then inventories the actual resolved versions, including indirect dependencies and pip. The scanner is pinned through `tools/requirements-audit.txt`.
- Runs pip-audit against both inventories. Findings, skipped packages, incomplete reports, and scanner failures fail the job. A report must cover every inventoried package and version before it can be classified as clean.
- Attempts the second scan even when the first scan fails. Existing test jobs remain unchanged.
- Writes a run summary and attempts to upload **dependency-scan-evidence** even after failures. The artifact contains inventories, manifest snapshots, commands, timestamps, reports and logs, with 30-day retention. Save relevant evidence before it expires.

Coverage is limited to this job's environments. Other CI jobs resolve dependencies separately. The review-analysis/NLP environment still needs a separate assessment. No third-party npm packages are currently declared or locked; the inventory records npm scope for review. New npm dependencies require extending the assessment.

## Repeat locally

From the repository root, use Python 3.13 when available. Choose fresh output directories for every attempt; the tools deliberately refuse to overwrite evidence.

```bash
python3 -m venv .venv-ci
.venv-ci/bin/python -m pip install -r tools/requirements-security.txt
.venv-ci/bin/python -m pip install -r backend/requirements-dev.txt
python3 -m venv .venv-ci-audit
.venv-ci-audit/bin/python -m pip install -r tools/requirements-security.txt
.venv-ci-audit/bin/python -m pip install -r tools/requirements-audit.txt

python3 tools/dependency_inventory.py --python .venv-ci/bin/python --scanner-python .venv-ci-audit/bin/python --output .security-ci/backend-inventory
python3 tools/run_dependency_scan.py --inventory .security-ci/backend-inventory --scanner-python .venv-ci-audit/bin/python --output .security-ci/backend-scan

python3 tools/dependency_inventory.py --python .venv-ci-audit/bin/python --scanner-python .venv-ci-audit/bin/python --output .security-ci/scanner-inventory
python3 tools/run_dependency_scan.py --inventory .security-ci/scanner-inventory --scanner-python .venv-ci-audit/bin/python --output .security-ci/scanner-scan

python3 -m unittest discover -s tests -p test_dependency_tools.py -v
```

## Local verification — October 29, 2026

The workflow commands were exercised locally on macOS with Python 3.12.6. Both scans completed with no known vulnerabilities detected: 23 backend/test packages and 29 scanner packages. Controlled tests verified nonzero exits for findings, incomplete reports and scanner failures without installing vulnerable packages. All 240 Python tests passed in the fresh backend/test environment (one existing deprecation warning). Workflow YAML and embedded shell/Python syntax were checked.

Local results are stored in the ignored `.security-ci/` directory. They do not establish that the hosted Python 3.13 job has passed. After publishing, record the actual GitHub Actions run and download its evidence artifact for the assessment.
