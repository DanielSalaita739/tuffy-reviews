
export function formatProductPrice(price, currency = "USD") {
  // Sprint 5: Distinguish missing prices from actual zero prices.
  if (
    price === null ||
    price === undefined ||
    price === "" ||
    (typeof price === "string" && price.trim() === "")
  ) {
    return "Price unavailable";
  }

  const numericPrice = Number(price);

  if (
    !Number.isFinite(numericPrice) ||
    numericPrice < 0
  ) {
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
  if (
    typeof retailer !== "string" ||
    retailer.trim() === ""
  ) {
    return "Retailer unavailable";
  }

  return retailer.trim();
}

export function formatProductRating(rating) {
  // Missing ratings must not be displayed as 0/5.
  if (
    rating === null ||
    rating === undefined ||
    rating === "" ||
    (typeof rating === "string" && rating.trim() === "")
  ) {
    return "No rating";
  }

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
  if (
    typeof imageUrl !== "string" ||
    imageUrl.trim() === ""
  ) {
    return null;
  }

  try {
    const url = new URL(imageUrl);

    // Only allow HTTP and HTTPS image URLs.
    if (
      url.protocol !== "http:" &&
      url.protocol !== "https:"
    ) {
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
      typeof product.name === "string" &&
      product.name.trim()
        ? product.name.trim()
        : "Product unavailable",

    retailer: formatProductRetailer(
      product.retailer
    ),

    price: formatProductPrice(
      product.price,
      product.currency
    ),

    rating: formatProductRating(
      product.rating
    ),

    image: getSafeProductImage(
      product.image
    ),
  };
}
