# Dependency remediation and verification

**Owner:** Allen Tarasyuk · **Date:** October 28, 2026 (America/Los_Angeles)

## Changes

| Environment | Package | Before | After |
| --- | --- | --- | --- |
| Backend/tests | certifi | 2026.7.22 | 2026.10.23 |
| Backend/tests | pip | 24.2 | 26.2 |
| Scanner tooling | pip | 24.2 | 26.2 |

The backend lock now pins certifi 2026.10.23. Backend requirements and the shared `tools/requirements-security.txt` enforce the tested security minimums; README setup applies them before installing application dependencies. Scanner certifi was already 2026.10.23. No other installed package versions changed.

The [certifi advisory](https://github.com/advisories/GHSA-6q48-6c7w-9gw2) recommends 2026.10.19 or later. pip 26.2 covers the reported fixed versions for all six pip findings, including the [latest reported fix](https://github.com/advisories/GHSA-qwm4-qh6w-59xr). Python 3.12.6 mitigates the older fallback-tar issue, but pip was updated for the other findings as well. Every initial finding is tracked in the [disposition record](evidence/2026-10-28-remediation/finding-dispositions.json); none was suppressed.

## Results

| Verification | Result |
| --- | --- |
| Backend/test rescan | 22 packages; zero reported vulnerabilities; zero skipped packages |
| Scanner-environment rescan | 29 packages; zero reported vulnerabilities; zero skipped packages |
| Python tests after updates in original checkout | 236 passed |
| Compatibility checks in both environments | No broken requirements |

Both scans completed with exit 0. The seven unique findings from the [initial assessment](https://github.com/allen-tarasyuk/tuffy-reviews/blob/4cb8ee8d54d488e234ef666fd6a756929a8cbd0f/docs/security/INITIAL-ASSESSMENT.md) were no longer reported. [Verification checks](evidence/2026-10-28-remediation/verification.json) confirmed package/version coverage, snapshot hashes, and the intended version changes.

The PR branch separately passed 233 Python tests and npm test. Its test set differs from the original checkout's pending work. The [GitHub Actions run](https://github.com/allen-tarasyuk/tuffy-reviews/actions/runs/40823669467) passed all four jobs for revision `752eb55`; subsequent documentation-only changes have their checks on [PR #72](https://github.com/allen-tarasyuk/tuffy-reviews/pull/72).

## Evidence

| Environment | Inventory | Original scan output | Command and timestamp |
| --- | --- | --- | --- |
| Backend/tests | [Inventory](evidence/2026-10-28-remediated-backend-inventory/inventory.json) · [Pinned snapshot](evidence/2026-10-28-remediated-backend-inventory/installed-requirements.txt) | [Report](evidence/2026-10-28-remediated-backend-scan/report.json) | [Status](evidence/2026-10-28-remediated-backend-scan/status.json) |
| Scanner | [Inventory](evidence/2026-10-28-remediated-scanner-inventory/inventory.json) · [Pinned snapshot](evidence/2026-10-28-remediated-scanner-inventory/installed-requirements.txt) | [Report](evidence/2026-10-28-remediated-scanner-scan/report.json) | [Status](evidence/2026-10-28-remediated-scanner-scan/status.json) |

[Post-update test output](evidence/2026-10-28-remediation/post-update-tests.stdout.log) and its [command and timestamp](evidence/2026-10-28-remediation/post-update-tests.json) support the 236-test result. Routine installation logs, duplicate test formats, and empty logs are retained locally rather than included in this PR.

The scans used the original Desktop checkout at `288377a63bc8821d297617373a20dfd8776671c1` with recorded uncommitted changes. They do not describe CI environments. UTC timestamps show October 29, corresponding to October 28 locally. Inventory snapshots preserve the declarations at scan time; PR preparation moved scanner minimums into the shared requirements file without changing installed versions.

## Repeat and remaining scope

Apply `tools/requirements-security.txt` to each environment before installing its requirements. To reproduce the exact tested updates, use `pip==26.2` in both environments and `certifi==2026.10.23` in the backend. Run `python -m pip check` and the application tests, then capture fresh inventories and scan them using the [scanning procedure](https://github.com/allen-tarasyuk/tuffy-reviews/blob/2cf07d4812ca3cec9765a91202d930da755681d4/docs/security/DEPENDENCY-SCANNING.md). Scanner helpers require the setup in [PR #70](https://github.com/allen-tarasyuk/tuffy-reviews/pull/70). Use new output directories to preserve earlier evidence.

**Overall assessment remains partial:** NLP/review-analysis and actual CI environments remain unassessed. Add CI scanning and update the individual Google Doc with the results and PR/Jira links. Clean local scans do not establish full application security or SOC 2 compliance.
