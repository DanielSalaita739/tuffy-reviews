
print("Tuffy Review Aggregation System")

reviews_by_source = {
    "Amazon": [
        {
            "stars": 5,
            "title": "Great product!",
            "body": "I love this product. It works perfectly.",
            "date": "2023-07-01",
        },
        {
            "stars": 3,
            "title": "It's okay",
            "body": "The product is decent, but I've seen better.",
            "date": "2023-07-02",
        },
    ],
    "Walmart": [
        {
            "rating": 4,
            "headline": "Pretty good",
            "reviewText": "I like this product, but it has some flaws.",
            "reviewDate": "2023-05-20",
        },
        {
            "rating": 2,
            "headline": "Not great",
            "reviewText": "I expected more from this product.",
            "reviewDate": "2023-06-15",
        },
    ],
    "Target": None  # Simulating a source with no reviews
}


def normalize_reviews(review, source, product_id, index):
    review_id = f"{product_id}_{source}_{index}"

    if source == "Amazon":
        rating = review["stars"]
        text = review["body"]
        date = review["date"]

    elif source == "Walmart":
        rating = review["rating"]
        text = review["reviewText"]
        date = review["reviewDate"]

    else:
        return None

    # Validate rating
    if isinstance(rating, bool) or not isinstance(rating, (int, float)):
        raise ValueError("Rating must be numeric")

    if not 1 <= rating <= 5:
        raise ValueError("Rating must be between 1 and 5")

    # Validate review text
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Review text cannot be empty")

    # Validate review date
    if not isinstance(date, str) or not date.strip():
        raise ValueError("Review date cannot be empty")

    # Return normalized review
    return {
        "review_id": review_id,
        "product_id": product_id,
        "source": source,
        "review_text": text.strip(),
        "review_date": date,
        "review_rating": rating,
    }


def collect_reviews(reviews_by_source, product_id):
    normalized_reviews = []

    for source, reviews in reviews_by_source.items():

        if reviews is None:
            print(f"WARNING: Source '{source}' unavailable")
            continue

        for index, review in enumerate(reviews, start=1):
            normalized = normalize_reviews(
                review, source, product_id, index
            )

            if normalized is not None:
                normalized_reviews.append(normalized)

    return normalized_reviews


def remove_duplicates(reviews):
    unique_reviews = []
    seen_reviews = set()

    for review in reviews:
        text = review["review_text"].strip().lower()

        if text in seen_reviews:
            print(
                f"WARNING: Duplicate review found: "
                f"'{review['review_text']}'"
            )
            continue

        seen_reviews.add(text)
        unique_reviews.append(review)

    return unique_reviews


def aggregate_reviews(reviews):
    """Calculate review statistics using consistent rating categories.

    SCRUM-236: Support integer and floating-point ratings while
    ensuring every valid rated review is represented in the
    rating distribution.

    Ratings are classified into the nearest whole-star category,
    with half-star values rounded upward. Ratings below one star
    are assigned to the lowest available category.

    Original rating values are preserved for average calculations.
    """

    total_reviews = len(reviews)

    rating_distribution = {
        "5_star": 0,
        "4_star": 0,
        "3_star": 0,
        "2_star": 0,
        "1_star": 0,
    }

    # Preserve existing empty-review behavior.
    if total_reviews == 0:
        return {
            "average_rating": 0,
            "total_reviews": 0,
            "rating_distribution": rating_distribution,
        }

    rating_total = 0

    for review in reviews:
        rating = review["review_rating"]

        # Reject Boolean and non-numeric rating values.
        if isinstance(rating, bool) or not isinstance(
            rating, (int, float)
        ):
            raise ValueError("Rating must be numeric")

        # Reject out-of-range and non-finite rating values.
        # The 0-5 range preserves SQLite compatibility.
        if not 0 <= rating <= 5:
            raise ValueError("Rating must be between 0 and 5")

        # Preserve the original rating for average calculations.
        rating_total += rating

        # SCRUM-236: Convert numeric ratings into consistent
        # whole-star categories, rounding half-star values upward.
        star_category = max(1, int(rating + 0.5))

        rating_key = f"{star_category}_star"

        rating_distribution[rating_key] += 1

    average_rating = rating_total / total_reviews

    return {
        "average_rating": round(average_rating, 2),
        "total_reviews": total_reviews,
        "rating_distribution": rating_distribution,
    }


if __name__ == "__main__":
    collected_reviews = collect_reviews(
        reviews_by_source,
        product_id="12345",
    )

    cleaned_reviews = remove_duplicates(collected_reviews)
    aggregation = aggregate_reviews(cleaned_reviews)

    print("\nFINAL REVIEWS:")

    for review in cleaned_reviews:
        print("-" * 40)
        print(f"Review ID: {review['review_id']}")
        print(f"Product ID: {review['product_id']}")
        print(f"Source: {review['source']}")
        print(f"Review Text: {review['review_text']}")
        print(f"Review Date: {review['review_date']}")
        print(f"Review Rating: {review['review_rating']}")

    print("\nAGGREGATED REVIEWS:")
    print(f"Average Rating: {aggregation['average_rating']}")
    print(f"Total Reviews: {aggregation['total_reviews']}")
    print(
        f"Rating Distribution: "
        f"{aggregation['rating_distribution']}"
    )
