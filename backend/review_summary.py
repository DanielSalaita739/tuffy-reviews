
"""Extract recurring product strengths and weaknesses from reviews."""

import re
from collections import defaultdict

from .review_sentiment import get_sentiment_model


# Initial aspect vocabulary. Can be expanded as we evaluate
# actual customer reviews from different product categories.
ASPECTS = {
    "package contents": {
        "keywords": (),  # Only explicit missing-component reports support this theme.
        "positive": "Complete package contents",
        "negative": "Reported missing included component",
    },
    "sound quality": {
        "keywords": ("sound", "audio", "speaker", "bass"),
        "positive": "Good sound quality",
        "negative": "Poor sound quality",
    },
    "battery life": {
        "keywords": ("battery", "charging", "charge"),
        "positive": "Good battery life",
        "negative": "Poor battery life",
    },
    "comfort": {
        "keywords": ("comfortable", "comfortably", "uncomfortable", "uncomfortably", "comfort", "fit", "fits"),
        "positive": "Comfortable to use",
        "negative": "Uncomfortable to use",
    },
    "durability": {
        "keywords": ("durable", "broken", "broke", "fragile", "sturdy"),
        "positive": "Durable construction",
        "negative": "Durability concerns",
    },
    "performance": {
        "keywords": ("performance", "speed", "fast", "slow", "lag"),
        "positive": "Good performance",
        "negative": "Poor performance",
    },
    "price": {
        "keywords": ("price", "expensive", "cheap", "value", "cost"),
        "positive": "Good value for money",
        "negative": "Poor value for money",
    },
}


def split_feedback(text):
    """Split a review into shorter feedback statements."""

    if not isinstance(text, str) or not text.strip():
        return []

    sentences = re.split(r"[.!?]+", text)

    feedback = []

    for sentence in sentences:
        clauses = re.split(
            r"\b(?:but|however)\b",
            sentence,
            flags=re.IGNORECASE,
        )

        feedback.extend(
            clause.strip(" ,;")
            for clause in clauses
            if clause.strip(" ,;")
        )

    return feedback



def identify_aspects(text):
    """Identify relevant product aspects without overlapping themes."""

    words = set(re.findall(r"\b\w+\b", text.lower()))

    detected = [
        aspect
        for aspect, config in ASPECTS.items()
        if any(keyword in words for keyword in config["keywords"])
    ]

    # Sound performance refers primarily to audio quality,
    # not general product performance.
    if "sound quality" in detected and "performance" in detected:
        detected.remove("performance")

    return detected



def reports_missing_component(text):
    """Recognize a direct arrival report, not a question or a generic 'without'.

    This is an explicit complaint rule independent of sentiment-model confidence.
    It does not infer that the product is defective or that every package is missing parts.
    """
    return bool(re.search(
        r"^(?:(?:the|this|my) (?:mouse|product|package|order)|it)?\s*"
        r"(?:arrived|came|was delivered|was shipped)\s+(?:in\s+)?without\s+"
        r"(?:(?:the|a|an|its)\s+)?(?:part|component|(?:usb\s+)?receiver|dongle)\b",
        text.strip(), flags=re.IGNORECASE,
    ))


def generate_review_summary(reviews, classifier=None):
    """Generate up to three pros and cons from review text."""

    statements = []
    seen_reviews = set()

    for review in reviews:
        text = review.get("text")

        if not isinstance(text, str) or not text.strip():
            continue

        # Normalize review text to detect repeated feedback.
        normalized = " ".join(text.lower().split())

        if normalized in seen_reviews:
            continue

        seen_reviews.add(normalized)

        for statement in split_feedback(text):
            aspects = identify_aspects(statement)
            if reports_missing_component(statement):
                aspects.append("package contents")

            if aspects:
                statements.append({
                    "text": statement,
                    "aspects": aspects,
                })

    if not statements:
        return {"pros": [], "cons": []}

    if classifier is None:
        classifier = get_sentiment_model()

    predictions = classifier(
        [statement["text"] for statement in statements],
        truncation=True,
        batch_size=8,
    )

    counts = defaultdict(int)

    for statement, prediction in zip(statements, predictions):
        sentiment = prediction["label"].lower()

        for aspect in statement["aspects"]:
            evidence_sentiment = "negative" if aspect == "package contents" else sentiment
            if evidence_sentiment in {"positive", "negative"}:
                counts[(aspect, evidence_sentiment)] += 1

    pros = []
    cons = []

    for (aspect, sentiment), count in sorted(
        counts.items(),
        key=lambda item: (-item[1], item[0][0]),
    ):
        description = ASPECTS[aspect][sentiment]

        if sentiment == "positive" and len(pros) < 3:
            pros.append(description)

        elif sentiment == "negative" and len(cons) < 3:
            cons.append(description)

    return {
        "pros": pros,
        "cons": cons,
    }
