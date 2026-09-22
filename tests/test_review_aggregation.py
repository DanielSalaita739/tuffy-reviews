from review_aggregation import remove_duplicates, collect_reviews, normalize_reviews

def test_remove_duplicates():
    reviews = [
        {
            "review_id": 1,
            "source": "Amazon",
            "review_text": "Great Product!"
        },
        {
            "review_id": 2,
            "source": "Walmart",
            "review_text": "It's okay"
        },
        {
            "review_id": 3,
            "source": "Amazon",
            "review_text": "Great product!"
        },
    ]

    result = remove_duplicates(reviews)
    assert len(result) == 2
    assert result[0]["review_text"] == "Great Product!"
    assert result[1]["review_text"] == "It's okay"

def test_missing_source_does_not_crash():
    reviews_by_source = {
        "Target" : None,
    }

    result = collect_reviews(reviews_by_source, "12345")
    assert result == []

def test_walmart_normalization():
    review = {
        "rating": 4,
        "headline": "Pretty good",
        "reviewText": "Good product.",
        "reviewDate": "2023-05-20"
    }

    result = normalize_reviews(
        review,
        "Walmart",
        "12345",
        1
    )

    assert result["source"] == "Walmart"
    assert result["review_rating"] == 4
    assert result["review_text"] == "Good product."
    assert result["review_id"] == "12345_Walmart_1"

def test_amazon_normalization():
    review = {
        "stars": 5,
        "title": "Great product!",
        "body": "Works perfectly.",
        "date": "2023-07-01"
    }

    result = normalize_reviews(
        review,
        "Amazon",
        "12345",
        1
    )

    assert result["source"] == "Amazon"
    assert result["review_rating"] == 5
    assert result["review_text"] == "Works perfectly."
    assert result["review_id"] == "12345_Amazon_1"

