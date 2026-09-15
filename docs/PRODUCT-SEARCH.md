# Sample product search

Search is local to the extension for this implementation. The API/SQLite health check is separate; product search is not connected to the backend yet.

Try `headphones` for two results, `wireless headphones` for one, or `keyboard` for an example with missing price and rating. Search ignores name case and extra spaces. All search words must match the product name or brand.

Try `https://example.com/products/wireless-headphones` for URL matching. Tracking query parameters, fragments, www, and trailing slashes are ignored. These are fictional demo URLs; no website is fetched. Unknown links return no matches.

Results display a sample illustration, name, retailer, price, and rating. They are plain list items, with no links, click actions, or product detail navigation. All catalog values are explicitly labeled as sample data.

The catalog and lookup logic live in `extension/product-search.mjs`. Future backend integration can replace the local lookup with the agreed API request. Existing teammate sections are unchanged.
