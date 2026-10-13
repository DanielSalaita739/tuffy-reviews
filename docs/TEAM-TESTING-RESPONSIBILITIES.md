# Team Testing Responsibilities

## DASH-303 - Define Team Testing Responsibilities

## Purpose

This document defines the proposed testing responsibilities for Sprint 3
so testing work can be divided by project area without unintentionally
duplicating the same tests. Final ownership should be confirmed with the
project team.

## My Primary Testing Responsibility

My primary responsibility is the browser extension and dashboard because
these are the areas I have been developing. My testing work will focus on
extension behavior and the Product and Reviews portions of the dashboard.

My proposed responsibilities are:

- Browser extension installation and startup behavior.
- Extension permissions and supported-page behavior.
- Browser tab and current-product detection.
- Product Dashboard functionality.
- Reviews Dashboard functionality.
- Loading, empty, and error states in the extension.
- Integration between the extension and team-provided APIs or data sources.
- Regression testing of extension functionality during later sprints.

## Team Coordination

Other team members should test the system areas that correspond to their
development responsibilities. The team should confirm ownership before
creating larger groups of tests so that important areas are covered without
unnecessary duplication.

When a test crosses more than one project area, the developers responsible
for those areas should coordinate the expected behavior and determine who
owns the test.

## Defect Ownership

The person who discovers a defect should record enough information to
reproduce it. The defect can then be assigned to the team member responsible
for the affected feature.

A failed integration test may require coordination between more than one
team member.

## Responsibility Status

The responsibilities above are proposed for my extension/dashboard work.
Responsibilities for other team members must be confirmed with the group
rather than assumed in this document.
