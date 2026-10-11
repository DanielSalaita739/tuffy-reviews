
"""Compare pretrained sentiment models on labeled reviews."""

import csv
from pathlib import Path
from time import perf_counter

from transformers import pipeline


DATA_PATH = Path(__file__).with_name("sentiment_test_data.csv")

MODELS = {
    "Twitter-RoBERTa": "cardiffnlp/twitter-roberta-base-sentiment-latest",
    "XLM-RoBERTa": "cardiffnlp/twitter-xlm-roberta-base-sentiment",
}


def load_test_data():
    with DATA_PATH.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    return [
        (row["text"], row["label"].lower())
        for row in rows
    ]


def evaluate_model(name, model_id, examples):
    print(f"\nEvaluating {name}")
    print("-" * 55)

    classifier = pipeline(
        "text-classification",
        model=model_id,
        device=-1,
    )

    texts = [text for text, _ in examples]
    expected = [label for _, label in examples]

    start = perf_counter()

    predictions = classifier(
        texts,
        truncation=True,
        batch_size=8,
    )

    elapsed = perf_counter() - start

    correct = 0

    for text, expected_label, result in zip(
        texts, expected, predictions
    ):
        predicted = result["label"].lower()

        if predicted == expected_label:
            correct += 1
        else:
            print(f"\nMISCLASSIFIED: {text}")
            print(f"  Expected: {expected_label}")
            print(f"  Predicted: {predicted}")
            print(f"  Confidence: {result['score']:.2%}")

    accuracy = correct / len(examples)

    print(f"\nCorrect predictions: {correct}/{len(examples)}")
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Total inference time: {elapsed:.3f} seconds")
    print(f"Average time per review: {elapsed / len(examples):.3f} seconds")

    return accuracy


def main():
    examples = load_test_data()

    if not examples:
        raise ValueError("The evaluation dataset is empty.")

    print(f"Loaded {len(examples)} labeled reviews.")

    results = {}

    for name, model_id in MODELS.items():
        results[name] = evaluate_model(name, model_id, examples)

    print("\nMODEL COMPARISON")
    print("=" * 55)

    for name, accuracy in results.items():
        print(f"{name}: {accuracy:.2%}")


if __name__ == "__main__":
    main()
