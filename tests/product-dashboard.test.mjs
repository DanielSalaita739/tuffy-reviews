import test from "node:test";
import assert from "node:assert/strict";

import {
  buildProductDisplay,
  formatProductPrice,
  getSafeProductImage,
} from "../../extension/product-display.mjs";

test("DASH-305 displays complete product information", () => {
  const product = {
    name: "Test Headphones",
    retailer: "Test Retailer",
    price: 99.99,
    currency: "USD",
    rating: 4.5,
    image: "https://example.com/headphones.jpg",
  };

  const display = buildProductDisplay(product);

  assert.equal(display.name, "Test Headphones");
  assert.equal(display.retailer, "Test Retailer");
  assert.equal(display.price, "$99.99");
  assert.equal(display.rating, "4.5/5");
  assert.equal(
    display.image,
    "https://example.com/headphones.jpg",
  );
});

test("DASH-305 handles missing product information", () => {
  const product = {
    name: "Incomplete Product",
  };

  const display = buildProductDisplay(product);

  assert.equal(display.name, "Incomplete Product");
  assert.equal(display.retailer, "Retailer unavailable");
  assert.equal(display.price, "Price unavailable");
  assert.equal(display.rating, "No rating");
  assert.equal(display.image, null);
});

test("DASH-305 handles an unavailable product", () => {
  const display = buildProductDisplay(null);

  assert.equal(display.name, "Product unavailable");
  assert.equal(display.retailer, "Retailer unavailable");
  assert.equal(display.price, "Price unavailable");
  assert.equal(display.rating, "No rating");
  assert.equal(display.image, null);
});

test("DASH-305 rejects invalid product prices", () => {
  assert.equal(
    formatProductPrice(undefined),
    "Price unavailable",
  );

  assert.equal(
    formatProductPrice("not-a-price"),
    "Price unavailable",
  );

  assert.equal(
    formatProductPrice(-25),
    "Price unavailable",
  );
});

test("DASH-305 prevents unsafe product image URLs", () => {
  assert.equal(
    getSafeProductImage("javascript:alert('test')"),
    null,
  );

  assert.equal(
    getSafeProductImage("not-a-url"),
    null,
  );

  assert.equal(
    getSafeProductImage("https://example.com/product.jpg"),
    "https://example.com/product.jpg",
  );
});
