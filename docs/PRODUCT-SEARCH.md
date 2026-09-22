# Sample product search

Search is local to the extension for this implementation. The API/SQLite health check is separate; product search is not connected to the backend yet.

Try `headphones` for two results, `wireless headphones` for one, or `keyboard` for an example with missing price and rating. Search ignores name case and extra spaces. All search words must match the product name or brand.

Try `https://example.com/products/wireless-headphones` for URL matching. Tracking query parameters, fragments, www, and trailing slashes are ignored. These are fictional demo URLs; no website is fetched. Unknown links return no matches.

Results display a sample illustration, name, retailer, price, and rating. They are plain list items, with no links, click actions, or product detail navigation. All catalog values are explicitly labeled as sample data.

The catalog and lookup logic live in `extension/product-search.mjs`. Future backend integration can replace the local lookup with the agreed API request. Existing teammate sections are unchanged.

## Automated search tests

From the repository root, run:

```sh
npm run test:search
```

Requires Node.js with its built-in test runner (available in Node 18.12.1, which was used to verify these tests) and npm. No npm install or additional packages are needed. `npm test` runs the same suite.

Tests use a fixed catalog and import the actual `searchProducts` function. They cover names, IDs returned, case/spacing, multiple matches, no matches, empty/invalid/overlong input, supported URL variations, different URLs, missing optional information, and repeated searches.

A passing run lists passing tests and exits with code 0. Failed assertions identify the failing test and exit with a nonzero code. This makes the command usable in a future shared CI workflow.

These tests check the local search logic. They do not test the browser layout, API, database, or dashboard navigation. The GitHub workflow below runs the same suite automatically.

## Automatic GitHub checks

`.github/workflows/product-search.yml` runs **Product Search Tests** for every pull request targeting `main` (when opened, updated, or reopened) and every push to `main`, including merges. There are no file filters, so unrelated changes still receive a clear search-test result.

The workflow uses Node.js 24 on a GitHub-hosted Linux runner. It runs `npm run test:search` directly, without installing packages or starting the backend. A failed test makes the job fail; the summary step does not hide that failure. Setup failures also fail the job.

To view results, open the pull request's **Checks** tab, or open **Actions → Product Search CI**. Select **Product Search Tests**, then **Run product search tests** for individual results. The run summary records the test-step outcome and tested commit. On pull requests, GitHub tests the proposed merge with the target branch.

This workflow is separate from the Python workflow being developed by a teammate in `feature/review-ci-tests`, so both can run without editing the same workflow file. It covers search testing only; build packaging and build versioning remain shared team work.

The check reports failures but does not itself block the Merge button. A repository administrator can make **Product Search Tests** required in the protection rules for `main` after the check has run. Repository protection settings are not changed by this work.

References: [GitHub Actions events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [Node.js setup action](https://github.com/actions/setup-node).
