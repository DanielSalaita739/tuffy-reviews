"""Exercise the actual packaged lexicon, rather than a stub classifier."""
from backend.offline_sentiment import classify_offline
from backend.review_sentiment import analyze_product_sentiment
from backend.review_summary import generate_review_summary


def test_offline_sentiment_handles_negation_and_mixed_reviews():
    labels = [r['label'] for r in classify_offline(['This is good.', 'This is not good.', 'It is a mouse.'])]
    assert labels == ['positive', 'negative', 'neutral']
    result = analyze_product_sentiment([
        {'reviewId': 'POS', 'text': 'I love this mouse!'},
        {'reviewId': 'NEG', 'text': 'I hate this mouse!'},
    ], classifier=classify_offline)
    assert result['sentiment'] == 'mixed'
    assert result['totalAnalyzed'] == 2
    assert {r['reviewId'] for r in result['reviews']} == {'POS', 'NEG'}


def test_offline_aspects_require_text_evidence():
    result = generate_review_summary([
        {'text': 'The battery life is excellent.'},
        {'text': 'The sound is horrible.'},
    ], classifier=classify_offline)
    assert result == {'pros': ['Good battery life'], 'cons': ['Poor sound quality']}
    assert generate_review_summary([{'text': 'Good product.'}],classifier=classify_offline) == {'pros': [], 'cons': []}


def test_saved_snapshot_pros_and_cons_use_actual_text():
    import json
    from backend.database import HERE
    snapshot = json.loads((HERE / 'real_products' / 'logitech-m185-reviews.json').read_text())
    result = generate_review_summary(
        [{'text': r['review_text']} for r in snapshot['reviews']],
        classifier=classify_offline,
    )
    assert result == {'pros': ['Comfortable to use'], 'cons': ['Reported missing included component']}


def test_missing_component_rule_does_not_invent_complaints():
    from backend.review_summary import reports_missing_component
    assert reports_missing_component('The mouse arrived without its USB receiver')
    assert reports_missing_component('Came without a dongle')
    for text in ['It arrived without problems', 'It did not arrive without a receiver',
                 'Did it arrive without a receiver?', 'I can use it without a receiver',
                 'The receiver is not missing', 'Good product']:
        assert not reports_missing_component(text)
    result = generate_review_summary([{'text': 'It arrived without problems.'}], classifier=classify_offline)
    assert result['cons'] == []
