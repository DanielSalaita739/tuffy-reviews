"""Import a sourced review snapshot and prepare transparent, offline analysis.

No network access, invented reviews, or pretrained model required at startup.
"""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from . import database
from .product_reviews import ProductReview
from .review_authenticity import calculate_authenticity
from .offline_sentiment import classify_offline
from .review_sentiment import analyze_product_sentiment
from .review_summary import generate_review_summary


class SavedReview(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    review_title: str | None = Field(default=None, max_length=200)
    is_excerpt: StrictBool = False
    reviewer_name: str = Field(min_length=1, max_length=200)
    rating: float = Field(ge=1, le=5, allow_inf_nan=False)
    review_text: str = Field(min_length=1, max_length=20000)
    review_date: date
    verified_purchase: StrictBool | None = None


class ReviewSnapshot(BaseModel):
    model_config = ConfigDict(extra='forbid')
    product_url: str
    source_url: str
    captured_on: date
    scope: str = Field(min_length=1)
    reviews: list[SavedReview] = Field(min_length=1, max_length=1000)


SUMMARY_PREFIX = 'Saved-review assessment: '
SOURCE = 'https://www.walmart.com/reviews/product/16207314'
PRODUCT = 'https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314'


def import_review_snapshot(path, product_id, source):
    """Validate before writing; preserve existing rows and teammate NLP analysis."""
    snapshot = ReviewSnapshot.model_validate_json(Path(source).read_text(encoding='utf-8'))
    if snapshot.product_url != PRODUCT or snapshot.source_url != SOURCE:
        raise ValueError('Snapshot must identify the supported Walmart product and review page.')
    with database.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        product = db.execute('SELECT * FROM products WHERE product_id=?', (product_id,)).fetchone()
        if product is None or product['is_demo'] or product['product_url'] != PRODUCT:
            raise ValueError('Snapshot does not match the selected real product.')
        inserted = 0
        for review in snapshot.reviews:
            # A teammate may already have collected the same review with a retailer ID.
            duplicate = db.execute(
                '''SELECT 1 FROM reviews WHERE product_id=? AND source_url=?
                   AND reviewer_name=? AND review_date=? AND trim(review_text)=?''',
                (product_id, snapshot.source_url, review.reviewer_name,
                 str(review.review_date), review.review_text),
            ).fetchone()
            if duplicate:
                continue
            # Stable content identity; do not claim a retailer review ID we do not have.
            identity = '\n'.join([product_id, SOURCE, review.reviewer_name,
                                   str(review.review_date), review.review_text])
            review_id = 'WR' + hashlib.sha256(identity.encode()).hexdigest()[:30]
            cursor = db.execute('''INSERT INTO reviews
                (review_id,product_id,reviewer_name,rating,review_text,review_date,
                 verified_purchase,source_retailer,source_url,review_title)
                VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(review_id) DO NOTHING''',
                (review_id,product_id,review.reviewer_name,review.rating,review.review_text,
                 str(review.review_date),review.verified_purchase,'Walmart',SOURCE,review.review_title))
            inserted += cursor.rowcount
        rows = db.execute('SELECT * FROM reviews WHERE product_id=? ORDER BY review_id', (product_id,)).fetchall()
        reviews = [ProductReview(reviewId=r['review_id'],productId=product_id,
                    reviewerName=r['reviewer_name'],rating=r['rating'],title=r['review_title'],
                    text=r['review_text'],date=r['review_date'],verifiedPurchase=r['verified_purchase'],
                    source=r['source_retailer'],sourceUrl=r['source_url']) for r in rows]
        metrics = calculate_authenticity(reviews)
        if any(r.is_excerpt for r in snapshot.reviews):
            metrics['confidence'] = 'low'
            metrics['confidenceExplanation'] = 'Low confidence: this selected subset includes short excerpts and multiple color variants; full source reviews were not analyzed.'
        existing = db.execute('SELECT summary FROM analyses WHERE product_id=?', (product_id,)).fetchone()
        # This assessment describes the saved subset with an explicit offline method.
        if existing is None or (existing['summary'] or '').startswith(SUMMARY_PREFIX):
            texts = [{'reviewId': r.reviewId, 'text': r.text} for r in reviews]
            sentiment = analyze_product_sentiment(texts, classifier=classify_offline)
            themes = generate_review_summary(texts, classifier=classify_offline)
            counts = sentiment['breakdown']
            text_summary = (
                'Offline text analysis (VADER rules): '
                f"{counts['positive']} positive, {counts['negative']} negative, "
                f"{counts['neutral']} neutral. This method can miss context and sarcasm. "
            )
            if not themes['pros'] and not themes['cons']:
                text_summary += 'No supported product pros or cons were identified in the saved text.'
            ratings = [r.rating for r in reviews if r.rating is not None]
            rating_summary = f'Average saved rating: {sum(ratings)/len(ratings):.1f}/5. ' if ratings else ''
            summary = (SUMMARY_PREFIX + f'{len(reviews)} saved reviews. ' + rating_summary +
                       f'Includes a review snapshot captured {snapshot.captured_on}. ' + snapshot.scope + ' '
                       'Trust scores are heuristic indicators, not proof of authenticity. '
                       + text_summary)
            db.execute('''INSERT INTO analyses (product_id,trust_score,suspicious_review_percentage,
                total_reviews,confidence,sentiment,summary,pros_json,cons_json)
                VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(product_id) DO UPDATE SET
                trust_score=excluded.trust_score,suspicious_review_percentage=excluded.suspicious_review_percentage,
                total_reviews=excluded.total_reviews,confidence=excluded.confidence,summary=excluded.summary,
                sentiment=excluded.sentiment,pros_json=excluded.pros_json,cons_json=excluded.cons_json''',
                (product_id,metrics['trustScore'],metrics['suspiciousReviewPercentage'],
                 metrics['totalReviews'],metrics['confidence'],sentiment['sentiment'],summary,
                 json.dumps(themes['pros']),json.dumps(themes['cons'])))
            db.execute('''INSERT INTO review_authenticity_explanations VALUES (?,?,?,?)
                ON CONFLICT(product_id) DO UPDATE SET breakdown_json=excluded.breakdown_json,
                confidence_explanation=excluded.confidence_explanation,review_results_json=excluded.review_results_json''',
                (product_id,json.dumps(metrics['trustScoreBreakdown']),metrics['confidenceExplanation'],
                 json.dumps(metrics['reviewResults'])))
        return inserted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('product_id')
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--db',type=Path,default=Path(os.getenv('TUFFY_DB_PATH',str(database.HERE/'data'/'tuffy.sqlite3'))))
    args = parser.parse_args()
    database.initialize(args.db)
    count = import_review_snapshot(args.db,args.product_id,args.snapshot)
    print(f'Imported {count} reviews. Saved review assessment ready for {args.product_id}.')


if __name__ == '__main__':
    main()
