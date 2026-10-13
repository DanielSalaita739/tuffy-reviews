
"""Evaluate real NLP sentiment predictions on challenging reviews."""

import csv
from collections import Counter
from pathlib import Path
from time import perf_counter

from backend.review_sentiment import get_sentiment_model


DATA_PATH = Path(__file__).with_name(
    "sentiment_challenge_data.csv"
)


def load_examples():
    with DATA_PATH.open(
        encoding="utf-8",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def main():
    examples = load_examples()

    classifier = get_sentiment_model()

    standard = [
        example
        for example in examples
        if example["label"] in {
            "positive",
            "negative",
            "neutral",
        }
    ]

    mixed = [
        example
        for example in examples
        if example["label"] == "mixed"
    ]

    print(f"Loaded {len(examples)} reviews.")
    print(f"Standard classification examples: {len(standard)}")
    print(f"Mixed-feedback examples: {len(mixed)}")

    start = perf_counter()

    predictions = classifier(
        [example["text"] for example in standard],
        truncation=True,
        batch_size=8,
    )

    elapsed = perf_counter() - start

    correct = 0
    errors = Counter()

    print("\nSTANDARD SENTIMENT RESULTS")
    print("-" * 60)

    for example, prediction in zip(
        standard,
        predictions,
    ):
        expected = example["label"]
        actual = prediction["label"].lower()

        if actual == expected:
            correct += 1
        else:
            errors[(expected, actual)] += 1

            print(f"\nReview: {example['text']}")
            print(f"Expected: {expected}")
            print(f"Predicted: {actual}")
            print(f"Confidence: {prediction['score']:.2%}")

    accuracy = correct / len(standard)

    print("\nPERFORMANCE SUMMARY")
    print(f"Correct: {correct}/{len(standard)}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Inference time: {elapsed:.3f} seconds")
    print(
        f"Average per review: "
        f"{elapsed / len(standard):.3f} seconds"
    )

    print("\nMIXED REVIEW INSPECTION")
    print("-" * 60)

    mixed_predictions = classifier(
        [example["text"] for example in mixed],
        truncation=True,
        batch_size=8,
    )

    for example, prediction in zip(
        mixed,
        mixed_predictions,
    ):
        print(f"\nReview: {example['text']}")
        print(f"Predicted overall sentiment: {prediction['label']}")
        print(f"Confidence: {prediction['score']:.2%}")

    print("\nMisclassification breakdown:")
    for (expected, actual), count in errors.items():
        print(f"{expected} -> {actual}: {count}")


if __name__ == "__main__":
    main()
