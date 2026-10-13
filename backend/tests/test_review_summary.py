
"""Tests for automated product pros and cons generation."""

from backend.review_summary import (
    split_feedback,
    identify_aspects,
    generate_review_summary,
)


def fake_classifier(texts, **kwargs):
    """Simulate sentiment predictions for automated testing."""

    def predict(text):
        text = text.lower()

        negative_words = (
            "terrible", "poor", "bad", "broken",
            "uncomfortable", "slow", "expensive",
            "disappointing", "fragile",
        )

        positive_words = (
            "great", "excellent", "good", "amazing",
            "comfortable", "fast", "durable",
            "affordable", "sturdy",
        )

        if any(word in text for word in negative_words):
            return {"label": "negative", "score": 0.95}

        if any(word in text for word in positive_words):
            return {"label": "positive", "score": 0.95}

        return {"label": "neutral", "score": 0.80}

    if isinstance(texts, str):
        return [predict(texts)]

    return [predict(text) for text in texts]


def test_split_mixed_feedback():
    result = split_feedback(
        "Great sound quality, but terrible battery life."
    )

    assert result == [
        "Great sound quality",
        "terrible battery life",
    ]


def test_identify_battery_aspect():
    assert identify_aspects(
        "The battery life is terrible"
    ) == ["battery life"]


def test_positive_feedback_generates_pro():
    reviews = [
        {"text": "Excellent sound quality."},
        {"text": "Great audio performance."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert "Good sound quality" in result["pros"]


def test_negative_feedback_generates_con():
    reviews = [
        {"text": "Terrible battery life."},
        {"text": "Poor battery performance."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert "Poor battery life" in result["cons"]


def test_mixed_review_generates_pro_and_con():
    reviews = [
        {
            "text": (
                "Great sound quality, "
                "but terrible battery life."
            )
        }
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert "Good sound quality" in result["pros"]
    assert "Poor battery life" in result["cons"]


def test_repeated_feedback_is_grouped():
    reviews = [
        {"text": "Great sound quality."},
        {"text": "Excellent audio quality."},
        {"text": "Amazing sound."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert result["pros"].count("Good sound quality") == 1


def test_maximum_three_pros_and_cons():
    reviews = [
        {"text": "Great sound."},
        {"text": "Excellent battery life."},
        {"text": "Very comfortable."},
        {"text": "Durable construction."},
        {"text": "Good value for the price."},
        {"text": "Terrible audio."},
        {"text": "Poor battery life."},
        {"text": "Uncomfortable fit."},
        {"text": "Fragile construction."},
        {"text": "Expensive price."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert len(result["pros"]) <= 3
    assert len(result["cons"]) <= 3


def test_empty_reviews():
    result = generate_review_summary(
        [],
        classifier=fake_classifier,
    )

    assert result == {
        "pros": [],
        "cons": [],
    }


def test_neutral_feedback_does_not_generate_insights():
    reviews = [
        {"text": "The headphones have a battery."},
        {"text": "The product includes speakers."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert result["pros"] == []
    assert result["cons"] == []


def test_duplicate_reviews_are_not_processed_twice():
    reviews = [
        {"text": "Great sound quality."},
        {"text": "great sound quality."},
        {"text": "  Great   sound quality.  "},
    ]

    calls = []

    def tracking_classifier(texts, **kwargs):
        calls.extend(texts)

        return [
            {"label": "positive", "score": 0.95}
            for _ in texts
        ]

    result = generate_review_summary(
        reviews,
        classifier=tracking_classifier,
    )

    assert len(calls) == 1
    assert result["pros"] == ["Good sound quality"]
    assert result["cons"] == []


def test_contradictory_feedback():
    """Preserve positive and negative feedback about the same aspect."""

    reviews = [
        {"text": "Great battery life."},
        {"text": "Terrible battery life."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert "Good battery life" in result["pros"]
    assert "Poor battery life" in result["cons"]


def test_frequent_themes_are_prioritized():
    """Rank recurring feedback above less common feedback."""

    reviews = [
        {"text": "Great sound quality."},
        {"text": "Excellent audio quality."},
        {"text": "Amazing sound performance."},
        {"text": "Good battery life."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert result["pros"][0] == "Good sound quality"
    assert "Good battery life" in result["pros"]


def test_sound_performance_not_duplicated():
    """Sound performance should not create redundant themes."""

    reviews = [
        {"text": "Great sound performance."},
    ]

    result = generate_review_summary(
        reviews,
        classifier=fake_classifier,
    )

    assert result["pros"] == ["Good sound quality"]
    assert result["cons"] == []
