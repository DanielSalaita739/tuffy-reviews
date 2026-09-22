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

These tests check the local search logic. They do not test the browser layout, API, database, or dashboard navigation. Adding this suite to CI is separate work; no workflow is added here.
