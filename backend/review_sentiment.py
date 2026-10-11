
"""Analyze customer review sentiment using pretrained NLP."""

from collections import Counter
from functools import lru_cache

from .product_reviews import get_product_reviews

MODEL_NAME = "cardiffnlp/twitter-xlm-roberta-base-sentiment"

VALID_SENTIMENTS = {"positive", "negative", "neutral"}


@lru_cache(maxsize=1)
def get_sentiment_model():
    """Load the pretrained model once and reuse it."""

    from transformers import pipeline

    return pipeline(
        "text-classification",
        model=MODEL_NAME,
        device=-1,
    )


def classify_review_sentiment(text, classifier=None):
    """Classify one review and return its label and confidence."""

    if not text or not text.strip():
        return {
            "sentiment": "neutral",
            "confidence": 0.0,
        }

    if classifier is None:
        classifier = get_sentiment_model()

    result = classifier(text, truncation=True)[0]

    sentiment = result["label"].lower()

    if sentiment not in VALID_SENTIMENTS:
        raise ValueError(f"Unexpected sentiment label: {sentiment}")

    return {
        "sentiment": sentiment,
        "confidence": float(result["score"]),
    }


def analyze_product_sentiment(reviews, classifier=None):
    """Analyze multiple reviews and calculate overall sentiment."""

    valid_reviews = [
        review
        for review in reviews
        if isinstance(review.get("text"), str)
        and review["text"].strip()
    ]

    if not valid_reviews:
        return {
            "sentiment": None,
            "totalAnalyzed": 0,
            "breakdown": {
                "positive": 0,
                "negative": 0,
                "neutral": 0,
            },
            "reviews": [],
        }

    if classifier is None:
        classifier = get_sentiment_model()

    texts = [review["text"] for review in valid_reviews]

    predictions = classifier(
        texts,
        truncation=True,
        batch_size=8,
    )

    analyzed_reviews = []

    for review, prediction in zip(valid_reviews, predictions):
        sentiment = prediction["label"].lower()

        if sentiment not in VALID_SENTIMENTS:
            raise ValueError(f"Unexpected sentiment label: {sentiment}")

        analyzed_reviews.append({
            "reviewId": review.get("reviewId"),
            "sentiment": sentiment,
            "confidence": float(prediction["score"]),
        })

    counts = Counter(
        review["sentiment"]
        for review in analyzed_reviews
    )

    positive = counts["positive"]
    negative = counts["negative"]
    neutral = counts["neutral"]

    if positive == 0 and negative == 0:
        overall = "neutral"
    elif positive > 0 and negative > 0:
        ratio = positive / (positive + negative)

        if 0.35 <= ratio <= 0.65:
            overall = "mixed"
        elif positive > negative:
            overall = "positive"
        else:
            overall = "negative"
    elif positive > negative:
        overall = "positive"
    else:
        overall = "negative"

    return {
        "sentiment": overall,
        "totalAnalyzed": len(analyzed_reviews),
        "breakdown": {
            "positive": positive,
            "negative": negative,
            "neutral": neutral,
        },
        "reviews": analyzed_reviews,
    }


def get_product_sentiment(path, product_id, classifier=None):
    """Analyze customer reviews stored in SQLite for a product."""

    product_reviews = get_product_reviews(path, product_id)

    reviews = [
        {
            "reviewId": review.reviewId,
            "text": review.text,
        }
        for review in product_reviews.reviews
    ]

    return analyze_product_sentiment(
        reviews,
        classifier=classifier,
    )
