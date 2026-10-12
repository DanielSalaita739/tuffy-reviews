
"""Evaluate pros and cons generation with real NLP inference."""

from time import perf_counter

from backend.review_sentiment import get_sentiment_model
from backend.review_summary import generate_review_summary


def main():
    reviews = [
        {
            "text": (
                "The sound quality is amazing, "
                "but the battery life is terrible."
            )
        },
        {
            "text": (
                "Excellent audio quality, "
                "but charging takes too long."
            )
        },
        {
            "text": (
                "These headphones are very comfortable "
                "and the sound is fantastic."
            )
        },
        {
            "text": (
                "Great sound performance, "
                "but the battery drains quickly."
            )
        },
        {
            "text": (
                "The headphones are uncomfortable "
                "after several hours."
            )
        },
    ]

    print("Loading XLM-RoBERTa...")

    load_start = perf_counter()
    classifier = get_sentiment_model()
    load_time = perf_counter() - load_start

    print(f"Model loading time: {load_time:.3f} seconds")

    print("\nGenerating pros and cons...")

    start = perf_counter()
    result = generate_review_summary(
        reviews,
        classifier=classifier,
    )
    inference_time = perf_counter() - start

    print(f"Summary processing time: {inference_time:.3f} seconds")

    print("\nGENERATED PROS")
    print("-" * 40)

    for pro in result["pros"]:
        print(f"+ {pro}")

    print("\nGENERATED CONS")
    print("-" * 40)

    for con in result["cons"]:
        print(f"- {con}")



if __name__ == "__main__":
    main()
