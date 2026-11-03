# TuffyReviews — Manual Change Management Procedure

## Purpose

This procedure establishes a standardized process for reviewing,
testing, and approving source-code changes before merging them
into the main branch.

It supports SOC 2 CC8.1 — Change Management.

## Background

During Sprint 4, a controlled CI failure experiment identified
that GitHub Actions correctly detects unsuccessful tests.

However, the repository does not currently enforce successful
CI checks or mandatory teammate approvals before merging.

This manual procedure serves as an interim corrective control.

## Change Management Requirements

### 1. Pull Request Submission

Developers should submit routine source-code changes through
pull requests targeting the main branch.

Each pull request should include:
- A description of the changes.
- The associated Jira work item.
- Relevant testing evidence.
- Any known risks or limitations.

### 2. Automated CI Verification

Before merging, the developer must inspect the GitHub Actions
results associated with the pull request.

All applicable CI jobs must pass.

Pull requests containing unresolved test failures should not
be merged.

### 3. Teammate Review

At least one teammate other than the pull request author
must review and approve the proposed changes.

Approval should be recorded using GitHub's review functionality.

### 4. Merge Authorization

A pull request should only be merged after:
- Applicable automated tests pass.
- Teammate approval is recorded.
- Relevant documentation is complete.
- No unresolved blocking issues remain.

The person performing the merge is responsible for verifying
these conditions.

### 5. Evidence Retention

The following evidence should remain accessible:
- Pull request descriptions.
- Commit histories.
- GitHub Actions results.
- Teammate review records.
- Associated Jira work items.

## Known Limitations

This procedure is a manual security control.

The current repository configuration does not automatically
prevent developers from merging changes with failing CI checks
or without teammate approval.

Therefore, this procedure reduces procedural risk but does
not satisfy acceptance criteria requiring technical enforcement.

## Future Improvements

When supported repository protections become available:
- Require pull requests before merging.
- Require successful CI status checks.
- Require at least one teammate approval.
- Restrict unauthorized direct pushes.
- Reassess the effectiveness of the CC8.1 controls.
