// Local demo catalog. Backend search integration will be added later.
export const products = [
  { productId: "DEMO-H1", productName: "Sample Wireless Headphones", brand: "Demo Audio", retailer: "Example Store", productUrl: "https://example.com/products/wireless-headphones", image: "images/headphones.svg", price: 79.99, currency: "USD", rating: 4.3 },
  { productId: "DEMO-H2", productName: "Sample Wired Headphones", brand: "Demo Audio", retailer: "Example Store", productUrl: "https://example.com/products/wired-headphones", image: "images/headphones.svg", price: 29.99, currency: "USD", rating: 3.8 },
  { productId: "DEMO-K1", productName: "Sample Keyboard", brand: "Demo Office", retailer: "Example Store", productUrl: "https://example.com/products/keyboard", image: "images/keyboard.svg", price: null, currency: "USD", rating: null },
];

function productLink(value) {
  let url;
  try {
    url = new URL(/^https?:\/\//i.test(value) ? value : `https://${value}`);
  } catch {
    throw new Error("Enter a valid product link.");
  }
  if (!["http:", "https:"].includes(url.protocol) || url.username || url.password || !url.hostname.includes(".")) {
    throw new Error("Enter a valid http or https product link.");
  }
  // Ignore tracking parameters, fragments, www, and trailing slashes only.
  return `${url.host.toLowerCase().replace(/^www\./, "")}${url.pathname.replace(/\/+$/, "")}`;
}

export function searchProducts(input, catalog = products) {
  const query = input.trim();
  if (!query) throw new Error("Enter a product name or link.");
  if (query.length > 500) throw new Error("Keep your search under 501 characters.");
  const isLink = /^(?:[a-z][a-z0-9+.-]*:|www\.)/i.test(query) || /^[^\s/]+\.[^\s/]+\//.test(query);
  if (isLink) {
    if (/^[a-z][a-z0-9+.-]*:/i.test(query) && !/^https?:\/\//i.test(query)) {
      throw new Error("Use an http or https product link.");
    }
    if (/\s/.test(query)) throw new Error("Enter a product link without spaces.");
    const key = productLink(query);
    return catalog.filter(product => productLink(product.productUrl) === key);
  }
  const words = query.toLowerCase().split(/\s+/);
  return catalog.filter(product => {
    const name = `${product.productName} ${product.brand}`.toLowerCase();
    return words.every(word => name.includes(word));
  });
}
