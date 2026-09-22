print("Tuffy Review Aggregation System")

reviews_by_source = {
    "Amazon": [
        {
            "review ID": 12345,
            "stars": 5,
            "title": "Great product!",
            "body": "I love this product. It works perfectly.",
            "date": "2023-07-01",
        },
        {
            "review ID": 67890,
            "stars": 3,
            "title": "It's okay",
            "body": "The product is decent, but I've seen better.",
            "date": "2023-07-02",
        },
    ],
    "Walmart": [
        {
            "review ID": 54321,
            "rating": 4,
            "headline": "Pretty good",
            "reviewText": "I like this product, but it has some flaws.",
            "reviewDate": "2023-05-20",
        },
        {
            "review ID": 98765,
            "rating": 2,
            "headline": "Not great",
            "reviewText": "I expected more from this product.",
            "reviewDate": "2023-06-15",
        },
    ],
    "Target": None # [
       # {
            #"review_id": 12345
            #"rating": 5,
            #"headline": "Great product!",
            #"reviewText": "I love this product. It works perfectly",
            #"reviewDate": "2023-07-03",
        #}
    #]
}

def normalize_reviews(review, source, product_id, review_number):
    if source == "Amazon":
        return {
            "review_id": f"{product_id}_{source}_{review_number}",
            "product_id": product_id,
            "source": source,
            "review_text": review["body"],
            "review_date": review["date"],
            "review_rating": review["stars"],
        }
    elif source == "Walmart":
        return {
            "review_id": f"{product_id}_{source}_{review_number}",
            "product_id": product_id,
            "source": source,
            "review_text": review["reviewText"],
            "review_date": review["reviewDate"],
            "review_rating": review["rating"],
        }

def collect_reviews(reviews_by_source, product_id):
    normalized_reviews = []
    for source, reviews in reviews_by_source.items():
        if reviews is None:
            print(f"WARNING: Source '{source}' has no reviews available.")
            continue

        print(f"Found {len(reviews)} reviews for source '{source}'")

        for index, review in enumerate(reviews):
            normalized_review = normalize_reviews(review, source, product_id, index)
            normalized_reviews.append(normalized_review)

    return normalized_reviews

def remove_duplicates(reviews):
    unique_reviews = []
    seen_reviews = set()

    for review in reviews:

        if review is None:
            continue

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

if __name__ == "__main__":
    collected_reviews = collect_reviews(
        reviews_by_source,
        product_id="12345"
    )

    cleaned_reviews = remove_duplicates(collected_reviews)

    print("\nFINAL REVIEWS:")

    for review in cleaned_reviews:
        print(review)