export function formatProductPrice(price, currency = "USD") {
  const numericPrice = Number(price);

  if (!Number.isFinite(numericPrice) || numericPrice < 0) {
    return "Price unavailable";
  }

  const validCurrency =
    typeof currency === "string" && /^[A-Z]{3}$/.test(currency)
      ? currency
      : "USD";

  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: validCurrency,
    }).format(numericPrice);
  } catch {
    return `$${numericPrice.toFixed(2)}`;
  }
}

export function formatProductRetailer(retailer) {
  if (typeof retailer !== "string" || retailer.trim() === "") {
    return "Retailer unavailable";
  }

  return retailer.trim();
}

export function formatProductRating(rating) {
  const numericRating = Number(rating);

  if (
    !Number.isFinite(numericRating) ||
    numericRating < 0 ||
    numericRating > 5
  ) {
    return "No rating";
  }

  return `${numericRating}/5`;
}

export function getSafeProductImage(imageUrl) {
  if (typeof imageUrl !== "string" || imageUrl.trim() === "") {
    return null;
  }

  try {
    const url = new URL(imageUrl);

    if (url.protocol !== "http:" && url.protocol !== "https:") {
      return null;
    }

    return url.href;
  } catch {
    return null;
  }
}

export function buildProductDisplay(product) {
  if (!product || typeof product !== "object") {
    return {
      name: "Product unavailable",
      retailer: "Retailer unavailable",
      price: "Price unavailable",
      rating: "No rating",
      image: null,
    };
  }

  return {
    name:
      typeof product.name === "string" && product.name.trim()
        ? product.name.trim()
        : "Product unavailable",

    retailer: formatProductRetailer(product.retailer),

    price: formatProductPrice(
      product.price,
      product.currency,
    ),

    rating: formatProductRating(product.rating),

    image: getSafeProductImage(product.image),
  };
}
