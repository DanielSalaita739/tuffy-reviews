
/**
 * Review Intelligence data validation and normalization.
 *
 * Sprint 5:
 * - Validate Trust Score breakdown factors.
 * - Validate confidence explanations.
 * - Validate individual review risk results.
 * - Preserve existing Review Intelligence functionality.
 *
 * Never calculate or infer review findings in the frontend.
 */

export function normalizeAnalysis(data, productId) {
  const invalid = () => {
    throw new Error(
      "Review analysis data is invalid for this product."
    );
  };

  // Validate product identity.
  if (
    !data ||
    data.productId !== productId ||
    typeof data.productName !== "string" ||
    !data.productName.trim()
  ) {
    invalid();
  }

  // Validate numerical analysis fields.
  for (const [field, maximum] of [
    ["trustScore", 100],
    ["suspiciousReviewPercentage", 100],
    ["totalReviews", Number.MAX_SAFE_INTEGER],
  ]) {
    if (
      data[field] != null &&
      (
        !Number.isSafeInteger(data[field]) ||
        data[field] < 0 ||
        data[field] > maximum
      )
    ) {
      invalid();
    }
  }

  // Validate confidence level.
  if (
    data.confidence != null &&
    !["low", "medium", "high"].includes(data.confidence)
  ) {
    invalid();
  }

  // Validate sentiment.
  if (
    data.sentiment != null &&
    !["positive", "negative", "neutral", "mixed"].includes(
      data.sentiment
    )
  ) {
    invalid();
  }

  // Validate sample/demo indicator.
  if (
    data.isSample != null &&
    typeof data.isSample !== "boolean"
  ) {
    invalid();
  }

  // Validate review summary.
  if (
    data.summary != null &&
    typeof data.summary !== "string"
  ) {
    invalid();
  }

  // Validate pros and cons.
  for (const field of ["pros", "cons"]) {
    if (
      data[field] != null &&
      (
        !Array.isArray(data[field]) ||
        data[field].some(
          item => typeof item !== "string"
        )
      )
    ) {
      invalid();
    }
  }

  /* =========================================================
     SPRINT 5: TRUST SCORE BREAKDOWN VALIDATION
     ========================================================= */

  if (
    data.trustScoreBreakdown != null &&
    (
      !Array.isArray(data.trustScoreBreakdown) ||
      data.trustScoreBreakdown.some(
        factor =>
          !factor ||
          typeof factor !== "object" ||
          Array.isArray(factor) ||
          typeof factor.factor !== "string" ||
          !factor.factor.trim() ||
          !Number.isSafeInteger(factor.count) ||
          factor.count < 0 ||
          !Number.isSafeInteger(factor.riskWeight) ||
          factor.riskWeight < 0 ||
          typeof factor.explanation !== "string"
      )
    )
  ) {
    invalid();
  }

  /* =========================================================
     SPRINT 5: CONFIDENCE EXPLANATION VALIDATION
     ========================================================= */

  if (
    data.confidenceExplanation != null &&
    typeof data.confidenceExplanation !== "string"
  ) {
    invalid();
  }

  /* =========================================================
     SPRINT 5: REVIEW RISK RESULTS VALIDATION
     ========================================================= */

  if (
    data.reviewResults != null &&
    (
      !Array.isArray(data.reviewResults) ||
      data.reviewResults.some(
        review =>
          !review ||
          typeof review !== "object" ||
          Array.isArray(review) ||
          !Number.isSafeInteger(review.riskScore) ||
          review.riskScore < 0 ||
          typeof review.suspicious !== "boolean" ||
          !Array.isArray(review.reasons) ||
          review.reasons.some(
            reason => typeof reason !== "string"
          ) ||
          (
            review.reviewId != null &&
            (
              (
                typeof review.reviewId !== "string" &&
                typeof review.reviewId !== "number"
              ) ||
              (
                typeof review.reviewId === "number" &&
                !Number.isSafeInteger(review.reviewId)
              )
            )
          )
      )
    )
  ) {
    invalid();
  }

  /* =========================================================
     NORMALIZED RESPONSE
     ========================================================= */

  return {
    ...data,

    // Existing Review Intelligence fields.
    trustScore:
      data.trustScore ?? null,

    suspiciousReviewPercentage:
      data.suspiciousReviewPercentage ?? null,

    totalReviews:
      data.totalReviews ?? null,

    confidence:
      data.confidence ?? null,

    sentiment:
      data.sentiment ?? null,

    summary:
      data.summary?.trim() || "No summary provided.",

    pros: (data.pros ?? [])
      .map(text => text.trim())
      .filter(Boolean),

    cons: (data.cons ?? [])
      .map(text => text.trim())
      .filter(Boolean),

    // Sprint 5: Trust Score factor breakdown.
    trustScoreBreakdown:
      data.trustScoreBreakdown ?? [],

    // Sprint 5: Explanation of confidence level.
    confidenceExplanation:
      data.confidenceExplanation?.trim() || null,

    // Sprint 5: Individual review detection results.
    reviewResults:
      data.reviewResults ?? [],
  };
}


/* =========================================================
   ANALYSIS WARNINGS
   ========================================================= */


export function analysisWarnings(data) {
  const warnings = [];

  // Preserve the original low-confidence warning.
  if (data.confidence === "low") {
    warnings.push(
      "Low confidence: treat these findings with caution."
    );
  }

  // Preserve the original limited-review warning.
  if (
    data.totalReviews != null &&
    data.totalReviews < 5
  ) {
    warnings.push(
      "Limited data: fewer than five reviews were used."
    );
  }

  return warnings;
}

