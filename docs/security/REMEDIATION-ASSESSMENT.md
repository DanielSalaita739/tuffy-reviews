# Dependency remediation and verification — Sprint 4

Student: Allen Tarasyuk · Group 4 · TuffyReviews  
Assessment date: October 28, 2026 (America/Los_Angeles). Scan timestamps are October 29 in UTC.  
Status: **Seven initial findings remediated in the two assessed local environments; overall control coverage remains partial.**

## Changes made

| Environment | Package | Before | After |
| --- | --- | --- | --- |
| Local backend/tests | certifi | 2026.7.22 | 2026.10.23 |
| Local backend/tests | pip | 24.2 | 26.2 |
| Scanner tooling | pip | 24.2 | 26.2 |

Scanner certifi was already 2026.10.23 and was unchanged. No other installed package versions changed, and pip-audit remains 2.10.1.

The backend lock file now pins certifi 2026.10.23. Backend requirements set certifi >=2026.10.23. The shared tools/requirements-security.txt sets pip >=26.2 and certifi >=2026.10.23 for application and scanner setup. README and the setup commands below apply these minimums before installing other dependencies. These floors prevent ordinary project setup from selecting the previously reported versions; future releases still require scanning. pip is installation tooling, not an application runtime dependency.

## Advisory review and decisions

The following GitHub-reviewed advisories were checked on October 28. Findings concern package trust or package installation; they do not establish that the running API was exploited. Fixed-version selections were verified by actual rescans, without suppressing any findings.

| Initial finding | Review and action |
| --- | --- |
| [certifi: PYSEC-2026-4320](https://github.com/advisories/GHSA-6q48-6c7w-9gw2) | The advisory rates the compromised certificate-chain risk Critical and recommends 2026.10.19 or later. Updated to 2026.10.23, already used in the scanner environment. Actual exposure depends on TLS use and attacker positioning; exploitation was not tested. |
| [pip: PYSEC-2026-1795](https://github.com/advisories/GHSA-4xh5-x5gv-qwph) | Fallback tar extraction issue; the captured Python 3.12.6 supports PEP 706, so this fallback path is mitigated according to the advisory. Nevertheless updated pip for the other findings as well. |
| [pip: PYSEC-2026-1796](https://github.com/advisories/GHSA-6vgw-5pg2-w6jp) | Malicious wheel path traversal; fixed in 26.0, covered by 26.2. |
| [pip: PYSEC-2026-2875](https://github.com/advisories/GHSA-58qw-9mgm-455v) | Ambiguous archive interpretation; fixed in 26.1, covered by 26.2. |
| [pip: PYSEC-2026-2876](https://github.com/advisories/GHSA-jp4c-xjxw-mgf9) | Imports during self-update checks after wheel installation; fixed in 26.1, covered by 26.2. |
| [pip: PYSEC-2026-196](https://github.com/advisories/GHSA-wf93-45jw-7689) | Entry-point path traversal during installation; fixed in 26.1.2, covered by 26.2. |
| [pip: PYSEC-2026-3721](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) | Doubly encoded URLs from a malicious package index; fixed in 26.2.0 (equivalent to 26.2). |

All seven findings are **updated and no longer reported in the assessed local environments**. This does not mark unscanned teammate/CI environments as fixed. See the [per-finding dispositions](evidence/2026-10-28-remediation/finding-dispositions.json).

## Verification results

| Check | Result |
| --- | --- |
| Python tests before updates | 236 passed |
| Python tests after updates | 236 passed; same two deprecation warnings as baseline |
| Scanner helper tests | 7 passed (also included in the Python suite; not 7 additional unique tests) |
| pip check in both environments | No broken requirements found |
| Installation dry runs against lock, backend, and scanner requirements | Satisfied by installed packages; no further installs needed |
| Fresh backend/test scan | 22 packages, zero reported vulnerabilities, zero skipped packages, exit 0 |
| Fresh scanner scan | 29 packages, zero reported vulnerabilities, zero skipped packages, exit 0 |

The original backend scan had 14 raw entries representing 7 unique findings. The original scanner scan had 12 entries representing the same six pip advisories. Both fresh scans now report no known vulnerabilities. No advisory was ignored, and both scans used `dry_run: false`.

The evidence check compared every scanned package/version with its inventory, checked snapshot hashes, and rechecked installed versions after scanning. Package names were normalized across hyphens, underscores, periods, and case. The only version changes were those in the table above. See [verification details](evidence/2026-10-28-remediation/verification.json).

Two test warnings concern deprecated Starlette/HTTPX and AnyIO interfaces and were present before the updates. Scanner logs also retain warnings about hash-pinned requirements and an unwritable cache; report coverage was complete and these were not scan failures. Installation used published wheels. No live retailer, real TLS attack, NLP model, or browser manual test is claimed.

## Evidence

Original evidence is preserved in the [initial assessment](https://github.com/allen-tarasyuk/tuffy-reviews/blob/4cb8ee8d54d488e234ef666fd6a756929a8cbd0f/docs/security/INITIAL-ASSESSMENT.md).

- [Backend inventory and source state](evidence/2026-10-28-remediated-backend-inventory/inventory.json)
- [Backend scan report](evidence/2026-10-28-remediated-backend-scan/report.json) and [exact command, times, and status](evidence/2026-10-28-remediated-backend-scan/status.json)
- [Scanner inventory](evidence/2026-10-28-remediated-scanner-inventory/inventory.json)
- [Scanner scan report](evidence/2026-10-28-remediated-scanner-scan/report.json) and [exact command, times, and status](evidence/2026-10-28-remediated-scanner-scan/status.json)
- [Baseline test output](evidence/2026-10-28-remediation/baseline-tests.stdout.log)
- [Post-update test output](evidence/2026-10-28-remediation/post-update-tests.stdout.log) and [JUnit results](evidence/2026-10-28-remediation/backend-tests.xml)
- [Backend installation log](evidence/2026-10-28-remediation/update-backend.stdout.log) and [scanner installation log](evidence/2026-10-28-remediation/update-scanner.stdout.log)
- [Other checks, commands, exit codes, and timestamps](evidence/2026-10-28-remediation/)

These tests and scans used the existing Desktop checkout, commit `288377a63bc8821d297617373a20dfd8776671c1`, including recorded uncommitted work. They do not describe a clean PR checkout or CI run. Inventory files include snapshots of dependency declarations. These evidence records were collected locally before PR preparation; they do not update Google Docs or Jira history.

## Repeat the verification

From the repository root after applying the requirement updates:

```sh
.venv/bin/python -m pip install -r tools/requirements-security.txt
.venv/bin/python -m pip install -r backend/requirements-lock.txt
.venv-audit/bin/python -m pip install -r tools/requirements-security.txt
.venv-audit/bin/python -m pip install -r tools/requirements-audit.txt
.venv/bin/python -m pip check
.venv-audit/bin/python -m pip check
.venv/bin/python -m pytest -q
```

For an exact reproduction of the tested upgrades, the installation logs record `pip==26.2` in both environments and `certifi==2026.10.23` in the backend. Broader setup ranges may resolve newer versions on a later date.

Use the [inventory and scanning procedure](https://github.com/allen-tarasyuk/tuffy-reviews/blob/2cf07d4812ca3cec9765a91202d930da755681d4/docs/security/DEPENDENCY-SCANNING.md) with a **new output directory for every attempt**, selecting `.venv/bin/python` and `.venv-audit/bin/python` separately. Do not reuse or overwrite the saved initial or remediation evidence. Capture a fresh inventory after any further dependency change.

## Remaining work and document update

- NLP/review-analysis and actual CI environments remain unassessed. Obtain their inventories and scans; do not substitute the clean local reports for that evidence.
- Add CI scanning in the next implementation step and retain its actual logs/results.
- Recheck npm scope if packages change; none were declared or locked at this snapshot.
- Add this remediation summary, scan evidence, and actual PR/Jira links to the individual Google Doc under a new dated update. Keep the initial screenshots as before-update evidence.
- Complete the final Sprint 4 assessment with the current coverage and any remaining gaps.

This remediation resolves the findings from the initial scans within the scanned local scope. Overall assessment remains partial; a clean scan is not proof of full application security or full SOC 2 compliance.

Scanner helpers and tools/requirements-audit.txt are supplied by [PR #70](https://github.com/allen-tarasyuk/tuffy-reviews/pull/70), which is pending review. Install that setup before repeating the scanner commands. Initial findings are recorded in [PR #71](https://github.com/allen-tarasyuk/tuffy-reviews/pull/71).

The recorded scan inventories preserve the dependency declarations as they existed during scanning. PR preparation moved the scanner security minimums into the shared requirements-security.txt to avoid overlapping the pending setup PR. Installed versions were unchanged; the shared file is verified separately in PR validation.

## PR branch validation

The isolated branch based on main passed 233 Python tests with the patched local interpreter and passed npm test. Its test set differs from the original Desktop checkout, which also contains pending work; the earlier 236-test result remains scoped to that checkout. The shared security requirements dry run succeeded without changing installed versions.

The first npm invocation passed its test cases but exited nonzero because its default cache was not writable. A retry with a temporary writable cache exited 0. Both outputs are retained in [PR validation evidence](evidence/2026-10-28-pr-validation/). These are local checks; GitHub Actions results belong to the PR.
