// Render backend-provided explanations as text; scoring stays in the backend.
export function renderAnalysisExplanations(data, document = globalThis.document) {
  const list = (id, values, empty) => {
    const items = (values.length ? values : [empty]).map(value => {
      const item = document.createElement('li');
      item.textContent = value;
      return item;
    });
    document.getElementById(id).replaceChildren(...items);
  };
  const factors = data?.trustScoreBreakdown ?? [];
  const results = data?.reviewResults ?? [];
  const names = new Map(factors.map(factor => [factor.factor, factor.explanation]));
  document.getElementById('confidence-explanation').textContent =
    data?.confidenceExplanation || 'Confidence information is unavailable.';
  document.getElementById('trust-score-explanation').textContent = factors.length
    ? 'Factor counts can overlap. Risk points apply to individual reviews, not directly to the Trust Score.'
    : 'Scoring details are unavailable.';
  list('trust-score-breakdown', factors.map(factor =>
    `${factor.factor.replaceAll('_', ' ')}: ${factor.count} review(s), ${factor.riskWeight} risk points. ${factor.explanation}`
  ), 'Detection factors are unavailable.');
  list('flagged-review-reasons', results.filter(result => result.suspicious).map(result =>
    `Review ${result.reviewId ?? '(ID unavailable)'} — ${result.riskScore} risk points: ${result.reasons.map(reason => names.get(reason) || reason.replaceAll('_', ' ')).join('; ') || 'Reasons unavailable.'}`
  ), results.length ? 'No analyzed reviews were flagged as suspicious.' : 'Individual review results are unavailable.');
  if (!data) document.getElementById('trust-score-details').open = false;
}
