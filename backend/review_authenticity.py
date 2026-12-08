
"""Review authenticity detection for Tuffy Reviews Sprint 5.

Detect potentially suspicious reviews, calculate authenticity
metrics, and provide explanations for Trust Scores and confidence.
"""

import re
from collections import Counter
from datetime import date


# Minimum risk score needed to flag a review.
SUSPICIOUS_THRESHOLD = 40

# Risk points assigned to individual review signals.
RISK_WEIGHTS = {
    "duplicate_text": 40,
    "promotional_language": 25,
    "unverified_purchase": 15,
    "posting_spike": 20,
}

# Sprint 5: Human-readable explanations for detection signals.
RISK_EXPLANATIONS = {
    "duplicate_text": (
        "Multiple reviews contain identical normalized text "
        "of at least 20 characters."
    ),
    "promotional_language": (
        "The review contains wording matching a predefined "
        "promotional phrase."
    ),
    "unverified_purchase": (
        "The purchase is explicitly marked as unverified. "
        "Missing verification information is not penalized."
    ),
    "posting_spike": (
        "At least five reviews share the same posting date."
    ),
}

PROMOTIONAL_PHRASES = (
    "best product ever",
    "buy this now",
    "must buy",
    "highly recommend to everyone",
    "guaranteed satisfaction",
)


def normalize_text(text):
    """Normalize text to compare repeated reviews."""
    if not isinstance(text, str):
        return ""

    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def parse_review_date(value):
    """Convert supported review dates into date objects."""
    if not value:
        return None

    if isinstance(value, date):
        return value

    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def get_value(review, key, default=None):
    if isinstance(review, dict):
        return review.get(key, default)
    return getattr(review, key, default)


def detect_suspicious_reviews(reviews):
    """Evaluate reviews for potential authenticity concerns.

    Reviews may be dictionaries or Pydantic review objects.
    Each result includes the risk score, suspicious status,
    and detection reasons.
    """
    reviews = list(reviews)

    normalized_texts = [
        normalize_text(get_value(review, "text", ""))
        for review in reviews
    ]

    text_counts = Counter(
        text for text in normalized_texts
        if len(text) >= 20
    )

    review_dates = [
        parse_review_date(get_value(review, "date"))
        for review in reviews
    ]

    date_counts = Counter(
        review_date for review_date in review_dates
        if review_date is not None
    )

    results = []

    for index, review in enumerate(reviews):
        reasons = []
        risk_score = 0

        text = normalized_texts[index]

        # Duplicate reviews must contain enough text
        # to avoid flagging common short responses.
        if len(text) >= 20 and text_counts[text] >= 2:
            reasons.append("duplicate_text")
            risk_score += RISK_WEIGHTS["duplicate_text"]

        # Check for predefined promotional wording.
        if any(
            phrase in text for phrase in PROMOTIONAL_PHRASES
        ):
            reasons.append("promotional_language")
            risk_score += RISK_WEIGHTS["promotional_language"]

        # Only explicitly unverified reviews receive
        # this signal. Missing verification data is
        # not considered negative.
        verified = get_value(review, "verifiedPurchase")

        if verified is False or verified == 0:
            reasons.append("unverified_purchase")
            risk_score += RISK_WEIGHTS["unverified_purchase"]

        review_date = review_dates[index]

        # Posting-spike heuristic:
        # Five or more reviews on the same date.
        if (
            review_date is not None
            and date_counts[review_date] >= 5
        ):
            reasons.append("posting_spike")
            risk_score += RISK_WEIGHTS["posting_spike"]

        suspicious = risk_score >= SUSPICIOUS_THRESHOLD

        results.append({
            "reviewId": get_value(review, "reviewId"),
            "riskScore": risk_score,
            "suspicious": suspicious,
            "reasons": reasons,
        })

    return results


def build_trust_score_breakdown(review_results):
    """Summarize detection signals and their risk weights.

    Factor counts represent reviews triggering each signal.
    Counts may overlap because a review can trigger
    multiple signals.

    Risk weights contribute to individual review risk
    scores, not directly to the product Trust Score.
    """
    factor_counts = Counter()

    for result in review_results:
        for reason in result["reasons"]:
            factor_counts[reason] += 1

    breakdown = []

    for factor, weight in RISK_WEIGHTS.items():
        breakdown.append({
            "factor": factor,
            "count": factor_counts[factor],
            "riskWeight": weight,
            "explanation": RISK_EXPLANATIONS[factor],
        })

    return breakdown


def confidence_explanation(total_reviews):
    """Explain confidence based on review sample size."""

    if total_reviews == 0:
        return (
            "Low confidence: no reviews are available "
            "for authenticity analysis."
        )

    if total_reviews < 5:
        return (
            "Low confidence: fewer than five reviews "
            "were analyzed."
        )

    if total_reviews < 20:
        return (
            "Moderate confidence: between five and "
            "nineteen reviews were analyzed."
        )

    return (
        "High confidence: at least twenty reviews "
        "were analyzed. This does not guarantee "
        "review authenticity."
    )


def calculate_authenticity(reviews):
    """Calculate explainable review authenticity metrics.

    The product Trust Score is calculated as:

        Trust Score = 100 - Suspicious Review Percentage

    Sprint 5 adds:
        - Trust Score factor breakdown
        - Confidence explanations

    Existing Sprint 4 scoring behavior is preserved.
    """
    reviews = list(reviews)
    results = detect_suspicious_reviews(reviews)

    total_reviews = len(results)

    suspicious_count = sum(
        1 for result in results
        if result["suspicious"]
    )

    # Sprint 5: Build the scoring factor breakdown.
    breakdown = build_trust_score_breakdown(results)

    # Handle products without reviews.
    if total_reviews == 0:
        return {
            "totalReviews": 0,
            "suspiciousReviews": 0,
            "suspiciousReviewPercentage": None,
            "trustScore": None,
            "confidence": "low",
            "confidenceExplanation": confidence_explanation(0),
            "trustScoreBreakdown": breakdown,
            "reviewResults": [],
        }

    suspicious_percentage = round(
        suspicious_count / total_reviews * 100
    )

    trust_score = 100 - suspicious_percentage

    explanation = confidence_explanation(total_reviews)
    if any(get_value(review, "isExcerpt", False) for review in reviews):
        confidence = "low"
        explanation = "Low confidence: this saved subset includes excerpts of reviews."
    elif total_reviews < 5:
        confidence = "low"
    elif total_reviews < 20:
        confidence = "medium"
    else:
        confidence = "high"

    return {
        "totalReviews": total_reviews,
        "suspiciousReviews": suspicious_count,
        "suspiciousReviewPercentage": suspicious_percentage,
        "trustScore": trust_score,
        "confidence": confidence,
        "confidenceExplanation": explanation,
        "trustScoreBreakdown": breakdown,
        "reviewResults": results,
    }
