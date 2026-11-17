import test from 'node:test';
import assert from 'node:assert/strict';
import { renderAnalysisExplanations } from '../../extension/analysis-explanations.mjs';

function dom() {
  const elements = new Map();
  const create = () => ({textContent: '', children: [], open: true,
    replaceChildren(...children) { this.children = children; },
    set innerHTML(value) { throw new Error('Untrusted HTML'); }});
  return { createElement: create, getElementById(id) {
    if (!elements.has(id)) elements.set(id, create());
    return elements.get(id);
  }};
}
const sample = { confidenceExplanation: 'Low confidence: fewer than five reviews.',
  trustScoreBreakdown: [{factor:'duplicate_text', count:2, riskWeight:40, explanation:'Repeated review text.'}],
  reviewResults: [{reviewId:'R1', suspicious:true, riskScore:40, reasons:['duplicate_text']},
    {reviewId:'R2', suspicious:false, riskScore:0, reasons:[]}] };

test('renders supplied explanations and only flagged reviews, without interpreting HTML', () => {
  const document = dom();
  renderAnalysisExplanations({...sample, confidenceExplanation:'<img onerror=alert(1)>'}, document);
  assert.equal(document.getElementById('confidence-explanation').textContent, '<img onerror=alert(1)>');
  const factors = document.getElementById('trust-score-breakdown').children;
  assert.match(factors[0].textContent, /2 review\(s\), 40 risk points/);
  const flagged = document.getElementById('flagged-review-reasons').children;
  assert.equal(flagged.length, 1);
  assert.match(flagged[0].textContent, /Review R1.*Repeated review text/);
});

test('switching, error, or loading clears old explanations and closes the panel', () => {
  const document = dom();
  renderAnalysisExplanations(sample, document);
  renderAnalysisExplanations(null, document);
  assert.equal(document.getElementById('trust-score-details').open, false);
  assert.match(document.getElementById('confidence-explanation').textContent, /unavailable/);
  assert.match(document.getElementById('flagged-review-reasons').children[0].textContent, /unavailable/);
});

test('missing optional fields remain distinct from an assessment with no flagged reviews', () => {
  const document = dom();
  renderAnalysisExplanations({}, document);
  assert.match(document.getElementById('flagged-review-reasons').children[0].textContent, /unavailable/);
  renderAnalysisExplanations({reviewResults:[{reviewId:'R1', suspicious:false}]}, document);
  assert.match(document.getElementById('flagged-review-reasons').children[0].textContent, /No analyzed reviews were flagged/);
});
