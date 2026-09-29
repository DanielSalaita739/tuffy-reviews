// Validate teammate-provided analysis; never calculate or infer findings here.
export function normalizeAnalysis(data, productId) {
  const invalid = () => { throw new Error("Review analysis data is invalid for this product."); };
  if (!data || data.productId !== productId || typeof data.productName !== "string"
      || !data.productName.trim()) invalid();
  for (const [field, maximum] of [["trustScore", 100], ["suspiciousReviewPercentage", 100],
    ["totalReviews", Number.MAX_SAFE_INTEGER]]) {
    if (data[field] != null && (!Number.isSafeInteger(data[field]) || data[field] < 0 || data[field] > maximum)) invalid();
  }
  if (data.confidence != null && !["low", "medium", "high"].includes(data.confidence)) invalid();
  if (data.sentiment != null && !["positive", "negative", "neutral", "mixed"].includes(data.sentiment)) invalid();
  if (data.isSample != null && typeof data.isSample !== "boolean") invalid();
  if (data.summary != null && typeof data.summary !== "string") invalid();
  for (const field of ["pros", "cons"]) {
    if (data[field] != null && (!Array.isArray(data[field]) || data[field].some(item => typeof item !== "string"))) invalid();
  }
  return { ...data, trustScore: data.trustScore ?? null,
    suspiciousReviewPercentage: data.suspiciousReviewPercentage ?? null,
    totalReviews: data.totalReviews ?? null, confidence: data.confidence ?? null,
    sentiment: data.sentiment ?? null,
    summary: data.summary?.trim() || "No summary provided.",
    pros: (data.pros ?? []).map(text => text.trim()).filter(Boolean),
    cons: (data.cons ?? []).map(text => text.trim()).filter(Boolean) };
}

export function analysisWarnings(data) {
  const warnings = [];
  if (data.confidence === "low") warnings.push("Low confidence: treat these findings with caution.");
  if (data.totalReviews != null && data.totalReviews < 5) warnings.push("Limited data: fewer than five reviews were used.");
  return warnings;
}
