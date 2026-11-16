"""Portable, offline text sentiment adapter for the saved-review assessment.

VADER ships its lexicon in the package; startup never downloads model weights.
This is an explicitly selected rule-based method, not the optional transformer.
"""
from functools import lru_cache


@lru_cache(maxsize=1)
def _analyzer():
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    return SentimentIntensityAnalyzer()


def classify_offline(texts, **_options):
    """Implement the classifier interface shared by sentiment and aspect extraction.

    VADER's documented compound thresholds define the label. The returned score
    is lexical sentiment proportion, not a calibrated probability/confidence.
    """
    if isinstance(texts, str):
        texts = [texts]
    predictions = []
    for text in texts:
        scores = _analyzer().polarity_scores(text)
        if scores['compound'] >= 0.05:
            label, key = 'positive', 'pos'
        elif scores['compound'] <= -0.05:
            label, key = 'negative', 'neg'
        else:
            label, key = 'neutral', 'neu'
        predictions.append({'label': label, 'score': scores[key]})
    return predictions
