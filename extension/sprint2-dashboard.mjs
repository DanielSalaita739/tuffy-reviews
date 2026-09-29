// Sprint 2 demo dashboard data and helpers.
// This keeps the extension usable while backend product/review endpoints are still being integrated.

const demoInsights = {
  "DEMO-H1": {
    reviewSummary: "Customers generally like the wireless sound quality, comfort, and battery life.",
    pros: ["Long battery life", "Comfortable fit", "Strong wireless audio"],
    cons: ["Microphone is average", "Costs more than the wired model"],
    trustScore: 86,
    suspiciousReviewPercentage: 12,
    priceHistory: [89.99, 84.99, 79.99],
  },
  "DEMO-H2": {
    reviewSummary: "Reviews favor the simple wired setup and low price, with mixed feedback on comfort.",
    pros: ["Affordable", "No charging required", "Simple setup"],
    cons: ["Cable limits movement", "Less comfortable for long sessions"],
    trustScore: 78,
    suspiciousReviewPercentage: 18,
    priceHistory: [34.99, 32.99, 29.99],
  },
  "DEMO-K1": {
    reviewSummary: "There is not enough sample review and pricing data yet to provide a complete assessment.",
    pros: ["Compact layout"],
    cons: ["Limited review data"],
    trustScore: null,
    suspiciousReviewPercentage: null,
    priceHistory: [],
  },
};

export function getProductInsights(productId) {
  return demoInsights[productId] ?? {
    reviewSummary: "No review summary is available for this sample product.",
    pros: [],
    cons: [],
    trustScore: null,
    suspiciousReviewPercentage: null,
    priceHistory: [],
  };
}

export function lowestPrice(prices) {
  return prices.length ? Math.min(...prices) : null;
}

export function trustMessage(score, suspiciousPercentage) {
  if (score == null) {
    return "Not enough review data is available to calculate a trust score.";
  }
  if (score >= 80) {
    return suspiciousPercentage == null
      ? "Review reliability looks strong in the current sample."
      : `Review reliability looks strong. About ${suspiciousPercentage}% of reviews were flagged for additional review.`;
  }
  if (score >= 60) {
    return suspiciousPercentage == null
      ? "Review reliability is mixed in the current sample."
      : `Review reliability is mixed. About ${suspiciousPercentage}% of reviews were flagged for additional review.`;
  }
  return suspiciousPercentage == null
    ? "Review reliability is low in the current sample."
    : `Review reliability is low. About ${suspiciousPercentage}% of reviews were flagged for additional review.`;
}

export function hasDemoInsights(productId) {
  return Object.hasOwn(demoInsights, productId);
}
