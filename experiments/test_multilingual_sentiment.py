
"""Evaluate multilingual NLP sentiment classification."""

from time import perf_counter
from transformers import pipeline

MODEL_NAME = "cardiffnlp/twitter-xlm-roberta-base-sentiment"

print("Loading multilingual sentiment model...")

start = perf_counter()

classifier = pipeline(
    "text-classification",
    model=MODEL_NAME,
    device=-1,
)

print(f"Model loaded in {perf_counter() - start:.2f} seconds")

reviews = [
    "These headphones sound amazing and are very comfortable.",
    "The battery stopped working after two days. Terrible product.",
    "The headphones arrived yesterday.",
    "Excellent sound quality, but the battery life is terrible.",
    "The product is not bad, but I expected better quality.",
]

print("\nMultilingual Sentiment Analysis Results")
print("-" * 65)

total_time = 0

for review in reviews:
    start = perf_counter()

    result = classifier(review, truncation=True)[0]

    elapsed = perf_counter() - start
    total_time += elapsed

    print(f"\nReview: {review}")
    print(f"Sentiment: {result['label']}")
    print(f"Confidence: {result['score']:.2%}")
    print(f"Processing time: {elapsed:.3f} seconds")

print("\nPerformance Summary")
print(f"Total inference time: {total_time:.3f} seconds")
print(f"Average inference time: {total_time / len(reviews):.3f} seconds")
