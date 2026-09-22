import test from "node:test";
import assert from "node:assert/strict";
import { searchProducts } from "../extension/product-search.mjs";

// Fixed fixtures keep tests independent of edits to the demo catalog.
const catalog = Object.freeze([
  Object.freeze({ productId: "TEST-101", productName: "Orbit Wireless Headphones", brand: "Orbit Audio", retailer: "Test Store", productUrl: "https://shop.example/products/wireless", image: "test-headphones.svg", price: 59.99, currency: "USD", rating: 4.2 }),
  Object.freeze({ productId: "TEST-102", productName: "Orbit Wired Headphones", brand: "Orbit Audio", retailer: "Test Store", productUrl: "https://shop.example/products/wired", image: "test-headphones.svg", price: 24.99, currency: "USD", rating: 3.9 }),
  Object.freeze({ productId: "TEST-103", productName: "Desk Keyboard", brand: "Desk Works", retailer: "Test Store", productUrl: "https://shop.example/products/keyboard", image: "test-keyboard.svg", price: null, currency: "USD", rating: null }),
]);
const ids = results => results.map(product => product.productId).sort();

test("full product name returns the correct ID and complete information", () => {
  assert.deepEqual(searchProducts("Orbit Wireless Headphones", catalog), [catalog[0]]);
});

test("partial name returns all matching products without unrelated products", () => {
  assert.deepEqual(ids(searchProducts("headphones", catalog)), ["TEST-101", "TEST-102"]);
});

test("name search ignores capitalization and extra spaces", () => {
  assert.deepEqual(ids(searchProducts("  ORBIT   wireless  ", catalog)), ["TEST-101"]);
});

test("search words may match the name and brand in a different order", () => {
  assert.deepEqual(ids(searchProducts("keyboard works", catalog)), ["TEST-103"]);
});

test("all words must match the same product", () => {
  assert.deepEqual(searchProducts("wireless keyboard", catalog), []);
});

test("unknown product returns no results", () => {
  assert.deepEqual(searchProducts("camera", catalog), []);
});

test("empty catalog returns no results", () => {
  assert.deepEqual(searchProducts("headphones", []), []);
});

for (const [label, input] of [["empty input", ""], ["spaces only", "   "], ["tabs and newlines", "\t\n"]]) {
  test(`${label} asks for a product name or link`, () => {
    assert.throws(() => searchProducts(input, catalog), /Enter a product name or link/);
  });
}

test("searches longer than 500 characters are rejected", () => {
  assert.throws(() => searchProducts("a".repeat(501), catalog), /Keep your search under/);
});

test("a 500-character search is allowed", () => {
  assert.deepEqual(searchProducts("a".repeat(500), catalog), []);
});

test("known product URL returns the correct product", () => {
  assert.deepEqual(ids(searchProducts("https://shop.example/products/wired", catalog)), ["TEST-102"]);
});

for (const url of [
  "https://www.shop.example/products/wireless/?ref=test#reviews",
  "http://SHOP.EXAMPLE/products/wireless",
  "shop.example/products/wireless",
]) {
  test(`supported URL variation matches: ${url}`, () => {
    assert.deepEqual(ids(searchProducts(url, catalog)), ["TEST-101"]);
  });
}

for (const url of [
  "https://other.example/products/wireless",
  "https://shop.example/products/missing",
  "https://shop.example:8443/products/wireless",
  "https://shop.example/products/WIRELESS",
]) {
  test(`different product address does not match: ${url}`, () => {
    assert.deepEqual(searchProducts(url, catalog), []);
  });
}

for (const url of [
  "https://",
  "https://shop.example/products/wire less",
  "ftp://shop.example/products/wireless",
  "javascript:alert(1)",
  "https://user:password@shop.example/products/wireless",
]) {
  test(`invalid or unsupported link is rejected: ${url}`, () => {
    assert.throws(() => searchProducts(url, catalog), /product link/);
  });
}

test("missing optional prices and ratings do not prevent a match", () => {
  const [product] = searchProducts("keyboard", catalog);
  assert.equal(product.productId, "TEST-103");
  assert.equal(product.price, null);
  assert.equal(product.rating, null);
});

test("search characters are treated as text rather than patterns", () => {
  for (const query of [".*", "%", "' OR 1=1 --", "<script>alert(1)</script>"]) {
    assert.deepEqual(searchProducts(query, catalog), []);
  }
});

test("repeated searches do not change the catalog or retain prior matches", () => {
  const before = JSON.stringify(catalog);
  assert.deepEqual(ids(searchProducts("headphones", catalog)), ["TEST-101", "TEST-102"]);
  assert.deepEqual(ids(searchProducts("keyboard", catalog)), ["TEST-103"]);
  assert.deepEqual(searchProducts("missing", catalog), []);
  assert.equal(JSON.stringify(catalog), before);
});
