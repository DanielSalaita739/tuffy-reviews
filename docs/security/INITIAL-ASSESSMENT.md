# Initial dependency vulnerability assessment — Sprint 4 card 2

Student: Allen Tarasyuk · Group 4 · TuffyReviews

Assessment date: October 27, 2026 at 10:38 PM PDT.
Status: **Local scans completed with findings; overall scope partially assessed.**

## Result

The actual backend/test inventory contained 22 packages. pip-audit 2.10.1 returned 14 advisory entries affecting certifi and pip. Deduplicating repeated entries by package, installed version, and advisory ID gives **7 unique findings: 1 for certifi and 6 for pip**. All 22 package/version pairs appear in the report with no skipped packages.

As supplementary coverage, the separate scanner environment was inventoried and scanned: **29 packages, 12 raw entries, 6 unique findings**, all for pip 24.2. These are the same six pip advisories as in the application environment, not six additional unique advisories. There are seven distinct package/version/advisory findings across both environments.

Both commands returned exit code 1 because findings were detected. These are completed scans with findings, not execution failures and not clean results. Raw reports were preserved without deduplication; `findings.json` supplies the deduplicated summary.

No packages were installed, updated, or removed during this card. Installed package versions were rechecked against both inventories after scanning and were unchanged. No remediation or regression testing is claimed here. Review and remediation belong to card 3.

## Findings

Fix versions below are reported by the scanner and are not yet tested remediation recommendations. Severity was not supplied in the reports and has not been independently assessed.

| Package | Installed version | Advisory | Reported fixed versions | Status |
| --- | --- | --- | --- | --- |
| certifi | 2026.7.22 | [PYSEC-2026-4320](https://github.com/advisories/GHSA-6q48-6c7w-9gw2) | 2026.10.18, 2026.10.19 | Open |
| pip | 24.2 | [PYSEC-2026-1795](https://github.com/advisories/GHSA-4xh5-x5gv-qwph) | 25.3 | Open |
| pip | 24.2 | [PYSEC-2026-1796](https://github.com/advisories/GHSA-6vgw-5pg2-w6jp) | 26.0 | Open |
| pip | 24.2 | [PYSEC-2026-2875](https://github.com/advisories/GHSA-58qw-9mgm-455v) | 26.1 | Open |
| pip | 24.2 | [PYSEC-2026-2876](https://github.com/advisories/GHSA-jp4c-xjxw-mgf9) | 26.1 | Open |
| pip | 24.2 | [PYSEC-2026-196](https://github.com/advisories/GHSA-wf93-45jw-7689) | 26.1.2 | Open |
| pip | 24.2 | [PYSEC-2026-3721](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) | 26.2, 26.2.0 | Open |

### Context for follow-up

- **certifi:** The report concerns trusted root certificates. Its duplicate entries list 2026.10.18 and 2026.10.19; the advisory description recommends 2026.10.19 or later. Preserve both source entries and verify the appropriate supported update in card 3.
- **pip:** These are package-installation tool findings, not proof that the running API is exploitable. Evaluate the preconditions for each advisory. The report for CVE-2025-8869 describes a Python PEP 706 mitigation; the captured Python version is 3.12.6, so applicability needs review before declaring that path exploitable. It remains recorded, not silently suppressed.
- **pip fixes:** 26.2 and 26.2.0 denote the same release in the final advisory entries. Select and test an appropriate version addressing the combined findings in card 3 rather than applying each listed version sequentially.

## Environment coverage and remaining gaps

| Area | Result | Next action |
| --- | --- | --- |
| Local backend and tests | Completed; 22 packages, 7 unique findings | Review and remediate certifi/pip findings under card 3. |
| Isolated scanner tooling | Completed; 29 packages, 6 unique pip findings | Review tooling update separately from application requirements. |
| Review-analysis / NLP environment | Not assessed; torch, transformers, sentencepiece, and protobuf absent locally; no separate project NLP environment found | Obtain the actual teammate environment inventory and scan it separately. Declared versions are not proof of installed versions. |
| GitHub Actions Python environments | Not assessed | Inventory and scan the actual CI environments when available. Local results do not establish CI package versions or security. |
| npm dependencies | Not applicable at this snapshot: none declared or locked | Recheck when package.json/package-lock.json change. |

Scanner tooling is supplementary coverage, not a substitute for the missing NLP or CI environments. Runtime/OS vulnerabilities, model weights, malware, and extension source-code security are outside this package scan. The overall proposal acceptance criteria are **not yet fully satisfied** because environments remain unassessed and findings remain open.

## Evidence and repeatability

Each inventory records exact package versions, Git commit, dirty-checkout status, dependency-file snapshots, Python version, platform, and scanner version. The scanned application checkout was at commit `288377a63bc8821d297617373a20dfd8776671c1` with recorded uncommitted changes. It is not a scan of PR #70's CI environment.

- [Application inventory](evidence/2026-10-27-initial-inventory/inventory.json)
- [Application installed versions](evidence/2026-10-27-initial-inventory/installed-requirements.txt)
- [Application raw report](evidence/2026-10-27-initial-scan/report.json)
- [Application command, time, exit code, and status](evidence/2026-10-27-initial-scan/status.json)
- [Application scanner log](evidence/2026-10-27-initial-scan/stderr.log)
- [Deduplicated findings and coverage](evidence/2026-10-27-initial-scan/findings.json)
- [Scanner environment inventory](evidence/2026-10-27-scanner-inventory/inventory.json)
- [Scanner environment report](evidence/2026-10-27-scanner-scan/report.json)
- [Scanner command, time, exit code, and status](evidence/2026-10-27-scanner-scan/status.json)
- [Evidence consistency checks](evidence/2026-10-27-initial-scan/evidence-validation.json)

Run commands from the repository root using the procedure in [the setup procedure from PR #70](https://github.com/allen-tarasyuk/tuffy-reviews/blob/2cf07d4812ca3cec9765a91202d930da755681d4/docs/security/DEPENDENCY-SCANNING.md). The exact executed commands are stored in the JSON files. For a new attempt, capture a fresh inventory and use new output directories to preserve existing evidence. Actual scans omit `--dry-run`; inventory collection alone does not query vulnerabilities.

## Follow-up work to track

1. Card 3 — review certifi findings and select/test an appropriate update.
2. Card 3 — review pip advisories and applicability, update affected environments as appropriate, and rescan both.
3. Coverage gap — obtain and scan the review-analysis environment, including indirect dependencies.
4. Coverage gap — inventory and scan the actual CI environment.

These are documented follow-up actions, not newly created Jira issues; no Jira IDs have been assigned here. Link the actual cards when creating/updating Jira.

Copy this summary and supporting evidence into the individual Google Doc while signed in. The repository report does not itself create Google Docs version-history evidence; no Google Doc has been edited by this task. These are initial assessment results, not a claim of full CC7.1 or SOC 2 compliance.
