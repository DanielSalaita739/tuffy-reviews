import pytest
from backend.review_aggregation import (
    aggregate_reviews,
    collect_reviews,
    normalize_reviews,
    remove_duplicates,
)


def test_remove_duplicates():
    reviews = [
        {
            "review_id": 1,
            "source": "Amazon",
            "review_text": "Great Product!",
            "review_rating": 5
        },
        {
            "review_id": 2,
            "source": "Walmart",
            "review_text": "It's okay",
            "review_rating": 3
        },
        {
            "review_id": 3,
            "source": "Amazon",
            "review_text": "Great product!",
            "review_rating": 5
        },
    ]

    result = remove_duplicates(reviews)

    assert len(result) == 2
    assert result[0]["review_text"] == "Great Product!"
    assert result[1]["review_text"] == "It's okay"


def test_missing_source_does_not_crash():
    reviews_by_source = {
        "Target": None,
    }

    result = collect_reviews(
        reviews_by_source,
        "12345",
    )

    assert result == []


def test_walmart_normalization():
    review = {
        "rating": 4,
        "headline": "Pretty good",
        "reviewText": "Good product.",
        "reviewDate": "2023-05-20",
    }

    result = normalize_reviews(
        review,
        "Walmart",
        "12345",
        1,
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
        "date": "2023-07-01",
    }

    result = normalize_reviews(
        review,
        "Amazon",
        "12345",
        1,
    )

    assert result["source"] == "Amazon"
    assert result["review_rating"] == 5
    assert result["review_text"] == "Works perfectly."
    assert result["review_id"] == "12345_Amazon_1"


def test_unknown_source_returns_none():
    review = {
        "rating": 5,
        "text": "Good review.",
    }

    result = normalize_reviews(
        review,
        "Target",
        "12345",
        1,
    )

    assert result is None


def test_aggregate_reviews():
    reviews = [
        {
            "review_id": "1",
            "review_rating": 5,
        },
        {
            "review_id": "2",
            "review_rating": 3,
        },
        {
            "review_id": "3",
            "review_rating": 4,
        },
        {
            "review_id": "4",
            "review_rating": 2,
        },
    ]

    result = aggregate_reviews(reviews)

    assert result["total_reviews"] == 4
    assert result["average_rating"] == 3.5

    assert result["rating_distribution"] == {
        "5_star": 1,
        "4_star": 1,
        "3_star": 1,
        "2_star": 1,
        "1_star": 0,
    }


def test_collect_reviews_multiple_sources():
    reviews_by_source = {
        "Amazon": [
            {
                "stars": 5,
                "title": "Great",
                "body": "Excellent product.",
                "date": "2023-07-01",
            },
        ],
        "Walmart": [
            {
                "rating": 4,
                "headline": "Good",
                "reviewText": "Pretty good product.",
                "reviewDate": "2023-05-20",
            },
        ],
    }

    result = collect_reviews(
        reviews_by_source,
        "12345",
    )

    assert len(result) == 2

    assert result[0]["source"] == "Amazon"
    assert result[0]["review_rating"] == 5
    assert result[0]["review_text"] == "Excellent product."

    assert result[1]["source"] == "Walmart"
    assert result[1]["review_rating"] == 4
    assert result[1]["review_text"] == "Pretty good product."

def test_missing_rating():
    review = {
        "title": "Good product",
        "body": "Works great!",
        "date": "2026-10-12"
    }

    with pytest.raises((KeyError, ValueError)):
        normalize_reviews(review, "Amazon", "12345", 1)


def test_empty_review_text():
    review = {
        "stars": 5,
        "title": "Empty review",
        "body": "   ",
        "date": "2026-10-12"
    }

    with pytest.raises(ValueError):
        normalize_reviews(review, "Amazon", "12345", 1)


def test_missing_review_date():
    review = {
        "stars": 4,
        "title": "Good product",
        "body": "Works well."
    }

    with pytest.raises((KeyError, ValueError)):
        normalize_reviews(review, "Amazon", "12345", 1)


@pytest.mark.parametrize("rating", [-1, 0, 6, 10])
def test_invalid_rating(rating):
    review = {
        "stars": rating,
        "title": "Invalid rating",
        "body": "Testing invalid ratings.",
        "date": "2026-10-12"
    }

    with pytest.raises(ValueError):
        normalize_reviews(review, "Amazon", "12345", 1)

def test_zero_reviews():
    reviews = []

    result = remove_duplicates(reviews)

    assert result == []


def test_one_review():
    reviews = [
        {
            "review_id": "R001",
            "product_id": "12345",
            "source": "Amazon",
            "review_text": "Great product!",
            "review_rating": 5
        }
    ]

    result = remove_duplicates(reviews)

    assert len(result) == 1
    assert result[0]["review_id"] == "R001"


def test_empty_retailer_list():
    reviews_by_source = {}

    result = collect_reviews(
        reviews_by_source,
        product_id="12345"
    )

    assert result == []


def test_source_with_no_reviews():
    reviews_by_source = {
        "Amazon": [],
        "Walmart": []
    }

    result = collect_reviews(
        reviews_by_source,
        product_id="12345"
    )

    assert result == []

def test_source_preserved():
    review = {
        "stars": 5,
        "title": "Great product",
        "body": "Excellent quality.",
        "date": "2026-10-12"
    }

    result = normalize_reviews(
        review, "Amazon", "12345", 1
    )

    assert result["source"] == "Amazon"


def test_review_text_preserved():
    review = {
        "stars": 4,
        "title": "Good product",
        "body": "Good battery life.",
        "date": "2026-10-12"
    }

    result = normalize_reviews(
        review, "Amazon", "12345", 1
    )

    assert result["review_text"] == "Good battery life."


def test_product_id_preserved():
    review = {
        "rating": 4,
        "headline": "Pretty good",
        "reviewText": "Works well.",
        "reviewDate": "2026-10-12"
    }

    result = normalize_reviews(
        review, "Walmart", "P1001", 1
    )

    assert result["product_id"] == "P1001"


def test_rating_preserved():
    review = {
        "stars": 3,
        "title": "Average product",
        "body": "It's okay.",
        "date": "2026-10-12"
    }

    result = normalize_reviews(
        review, "Amazon", "12345", 1
    )

    assert result["review_rating"] == 3



# SCRUM-236: Review Aggregation Data Integrity Regression Tests


def test_aggregate_mixed_numeric_ratings():
    """Integer and fractional ratings must all be counted."""

    reviews = [
        {"review_rating": 5},
        {"review_rating": 4.0},
        {"review_rating": 4.5},
        {"review_rating": 3},
    ]

    result = aggregate_reviews(reviews)

    assert result["total_reviews"] == 4
    assert result["average_rating"] == 4.12

    assert result["rating_distribution"] == {
        "5_star": 2,
        "4_star": 1,
        "3_star": 1,
        "2_star": 0,
        "1_star": 0,
    }

    assert sum(result["rating_distribution"].values()) == 4


@pytest.mark.parametrize(
    "rating, expected_category",
    [
        (0, "1_star"),
        (0.5, "1_star"),
        (1.0, "1_star"),
        (1.4, "1_star"),
        (1.5, "2_star"),
        (2.4, "2_star"),
        (2.5, "3_star"),
        (3.4, "3_star"),
        (3.5, "4_star"),
        (4.0, "4_star"),
        (4.4, "4_star"),
        (4.5, "5_star"),
        (5.0, "5_star"),
    ],
)
def test_rating_distribution_boundaries(
    rating, expected_category
):
    """Verify consistent classification at rating boundaries."""

    result = aggregate_reviews([
        {"review_rating": rating}
    ])

    assert result["total_reviews"] == 1
    assert result["average_rating"] == rating
    assert result["rating_distribution"][expected_category] == 1
    assert sum(result["rating_distribution"].values()) == 1


@pytest.mark.parametrize(
    "rating",
    [
        -1,
        5.1,
        6,
        True,
        False,
        None,
        "4",
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_aggregation_rejects_invalid_ratings(rating):
    """Invalid ratings must not corrupt aggregation results."""

    with pytest.raises(ValueError):
        aggregate_reviews([
            {"review_rating": rating}
        ])


def test_aggregate_empty_reviews():
    """Preserve the existing empty-data response contract."""

    result = aggregate_reviews([])

    assert result["total_reviews"] == 0
    assert result["average_rating"] == 0
    assert sum(result["rating_distribution"].values()) == 0


def test_aggregation_preserves_original_rating_average():
    """Distribution rounding must not change the numeric average."""

    reviews = [
        {"review_rating": 3.5},
        {"review_rating": 4.5},
    ]

    result = aggregate_reviews(reviews)

    assert result["average_rating"] == 4.0
    assert result["rating_distribution"]["4_star"] == 1
    assert result["rating_distribution"]["5_star"] == 1


def test_legacy_aggregation_uses_shared_implementation():
    """Prevent the legacy and backend calculations from diverging."""

    from review_aggregation import (
        aggregate_reviews as legacy_aggregate
    )

    assert legacy_aggregate is aggregate_reviews
