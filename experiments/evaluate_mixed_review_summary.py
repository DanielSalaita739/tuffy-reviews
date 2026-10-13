
"""Evaluate pros and cons extraction on mixed customer feedback."""

import csv
from pathlib import Path
from time import perf_counter

from backend.review_sentiment import get_sentiment_model
from backend.review_summary import generate_review_summary


DATA_PATH = Path(__file__).with_name(
    "sentiment_challenge_data.csv"
)


def main():
    with DATA_PATH.open(
        encoding="utf-8",
        newline="",
    ) as file:
        examples = list(csv.DictReader(file))

    mixed_reviews = [
        {"text": example["text"]}
        for example in examples
        if example["label"] == "mixed"
    ]

    print(f"Loaded {len(mixed_reviews)} mixed-feedback reviews.")

    start = perf_counter()
    classifier = get_sentiment_model()
    load_time = perf_counter() - start

    start = perf_counter()

    result = generate_review_summary(
        mixed_reviews,
        classifier=classifier,
    )

    processing_time = perf_counter() - start

    print("\nGENERATED PROS")
    print("-" * 45)

    for pro in result["pros"]:
        print(f"+ {pro}")

    print("\nGENERATED CONS")
    print("-" * 45)

    for con in result["cons"]:
        print(f"- {con}")

    print("\nPERFORMANCE")
    print(f"Model loading: {load_time:.3f} seconds")
    print(f"Summary processing: {processing_time:.3f} seconds")


if __name__ == "__main__":
    main()
