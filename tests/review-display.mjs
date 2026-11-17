
export function formatReviewRating(rating) {
  // Missing ratings must not be interpreted as zero.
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

export function buildReviewDisplay(review) {
  if (!review || typeof review !== "object") {
    return {
      title: "Untitled review",
      reviewer: "Anonymous",
      rating: "No rating",
      source: "Unknown source",
      date: "Date unavailable",
      text: "No review text available.",
    };
  }

  return {
    title:
      typeof review.title === "string" &&
      review.title.trim()
        ? review.title.trim()
        : "Untitled review",

    reviewer:
      typeof review.reviewer === "string" &&
      review.reviewer.trim()
        ? review.reviewer.trim()
        : "Anonymous",

    rating: formatReviewRating(review.rating),

    source:
      typeof review.source === "string" &&
      review.source.trim()
        ? review.source.trim()
        : "Unknown source",

    date:
      typeof review.date === "string" &&
      review.date.trim()
        ? review.date.trim()
        : "Date unavailable",

    text:
      typeof review.text === "string" &&
      review.text.trim()
        ? review.text.trim()
        : "No review text available.",
  };
}

export function reviewsStatusText(state) {
  switch (state.status) {
    case "waiting":
      return "Waiting for the selected product to load.";

    case "loading":
      return "Loading saved reviews\u2026";

    case "ready":
      return `${state.reviews.length} saved review${
        state.reviews.length === 1 ? "" : "s"
      } loaded for this product.`;

    case "empty":
      return "No reviews saved for this product yet.";

    case "error":
      return `Reviews could not be loaded. ${state.error}`;

    default:
      return "Select a product to load its saved reviews.";
  }
}
