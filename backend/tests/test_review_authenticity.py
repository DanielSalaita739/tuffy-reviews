
"""Tests for Sprint 4 review authenticity detection."""

from backend.review_authenticity import (
    calculate_authenticity,
    detect_suspicious_reviews,
)


def make_review(
    review_id,
    text,
    verified=True,
    review_date="2026-10-01",
):
    return {
        "reviewId": review_id,
        "text": text,
        "verifiedPurchase": verified,
        "date": review_date,
    }


def test_normal_review_not_flagged():
    reviews = [
        make_review(
            "R1",
            "The headphones sound clear and work well.",
        )
    ]

    result = detect_suspicious_reviews(reviews)

    assert result[0]["suspicious"] is False
    assert result[0]["riskScore"] == 0


def test_duplicate_reviews_flagged():
    reviews = [
        make_review("R1", "Amazing headphones with excellent sound."),
        make_review("R2", "Amazing headphones with excellent sound."),
    ]

    result = detect_suspicious_reviews(reviews)

    assert all(review["suspicious"] for review in result)
    assert all(
        "duplicate_text" in review["reasons"]
        for review in result
    )


def test_unverified_purchase_not_automatically_flagged():
    reviews = [
        make_review(
            "R1",
            "The battery lasts several hours.",
            verified=False,
        )
    ]

    result = detect_suspicious_reviews(reviews)

    assert result[0]["suspicious"] is False
    assert result[0]["riskScore"] == 15


def test_promotional_language_detected():
    reviews = [
        make_review("R1", "Best product ever! Buy this now!")
    ]

    result = detect_suspicious_reviews(reviews)

    assert "promotional_language" in result[0]["reasons"]


def test_posting_spike_detected():
    reviews = [
        make_review(
            f"R{i}",
            f"Different review number {i}",
            review_date="2026-10-01",
        )
        for i in range(5)
    ]

    result = detect_suspicious_reviews(reviews)

    assert all(
        "posting_spike" in review["reasons"]
        for review in result
    )


def test_combined_signals_flag_review():
    reviews = [
        make_review(
            "R1",
            "Best product ever!",
            verified=False,
        )
    ]

    result = detect_suspicious_reviews(reviews)

    assert result[0]["riskScore"] == 40
    assert result[0]["suspicious"] is True


def test_trust_score_calculation():
    reviews = [
        make_review("R1", "Excellent sound and battery life."),
        make_review("R2", "Excellent sound and battery life."),
        make_review("R3", "Comfortable headphones for daily use."),
        make_review("R4", "Good audio quality for the price."),
    ]

    result = calculate_authenticity(reviews)

    assert result["totalReviews"] == 4
    assert result["suspiciousReviews"] == 2
    assert result["suspiciousReviewPercentage"] == 50
    assert result["trustScore"] == 50


def test_no_reviews_has_no_trust_score():
    result = calculate_authenticity([])

    assert result["totalReviews"] == 0
    assert result["trustScore"] is None
    assert result["suspiciousReviewPercentage"] is None
    assert result["confidence"] == "low"


def test_missing_review_fields():
    reviews = [
        {
            "reviewId": "R1",
            "text": "Helpful product review.",
        }
    ]

    result = calculate_authenticity(reviews)

    assert result["trustScore"] == 100
    assert result["suspiciousReviews"] == 0


def test_trust_score_stays_within_bounds():
    reviews = [
        make_review(
            f"R{i}",
            "Best product ever! Buy this now!",
            verified=False,
        )
        for i in range(10)
    ]

    result = calculate_authenticity(reviews)

    assert 0 <= result["trustScore"] <= 100
    assert 0 <= result["suspiciousReviewPercentage"] <= 100
    assert result["trustScore"] == 0


def test_short_duplicate_phrases_not_flagged():
    reviews = [
        make_review("R1", "Good"),
        make_review("R2", "Good"),
    ]

    result = detect_suspicious_reviews(reviews)

    assert all(not review["suspicious"] for review in result)


def test_invalid_dates_do_not_crash():
    reviews = [
        make_review(
            "R1",
            "Normal review text.",
            review_date="invalid-date",
        )
    ]

    result = calculate_authenticity(reviews)

    assert result["totalReviews"] == 1
    assert result["trustScore"] == 100
