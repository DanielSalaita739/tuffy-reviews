
"""Review authenticity detection for Tuffy Reviews Sprint 4."""

import re
from collections import Counter
from datetime import date


SUSPICIOUS_THRESHOLD = 40

RISK_WEIGHTS = {
    "duplicate_text": 40,
    "promotional_language": 25,
    "unverified_purchase": 15,
    "posting_spike": 20,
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


def detect_suspicious_reviews(reviews):
    """Evaluate reviews for potential authenticity concerns.

    Reviews may be dictionaries or Pydantic review objects.
    """
    reviews = list(reviews)

    def get_value(review, key, default=None):
        if isinstance(review, dict):
            return review.get(key, default)
        return getattr(review, key, default)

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

        # Duplicate reviews must contain enough text to
        # avoid flagging common short responses.
        if len(text) >= 20 and text_counts[text] >= 2:
            reasons.append("duplicate_text")
            risk_score += RISK_WEIGHTS["duplicate_text"]

        if any(
            phrase in text for phrase in PROMOTIONAL_PHRASES
        ):
            reasons.append("promotional_language")
            risk_score += RISK_WEIGHTS["promotional_language"]

        # Only explicitly unverified reviews receive this
        # signal. Missing verification data is not negative.
        verified = get_value(review, "verifiedPurchase")

        if verified is False or verified == 0:
            reasons.append("unverified_purchase")
            risk_score += RISK_WEIGHTS["unverified_purchase"]

        review_date = review_dates[index]

        # Preliminary posting-spike heuristic:
        # at least five reviews on the same day.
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


def calculate_authenticity(reviews):
    """Calculate review authenticity metrics from saved reviews."""
    results = detect_suspicious_reviews(reviews)

    total_reviews = len(results)

    suspicious_count = sum(
        1 for result in results if result["suspicious"]
    )

    if total_reviews == 0:
        return {
            "totalReviews": 0,
            "suspiciousReviews": 0,
            "suspiciousReviewPercentage": None,
            "trustScore": None,
            "confidence": "low",
            "reviewResults": [],
        }

    suspicious_percentage = round(
        suspicious_count / total_reviews * 100
    )

    trust_score = 100 - suspicious_percentage

    # A preliminary sample-size confidence measure.
    if total_reviews < 5:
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
        "reviewResults": results,
    }
