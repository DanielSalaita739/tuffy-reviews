import test from 'node:test';
import assert from 'node:assert/strict';
import { renderReview, safeReviewSourceUrl } from '../../extension/saved-review-display.mjs';

// Minimal DOM records the real renderer's output and rejects unsafe HTML writes.
const document = { createElement(tag) { return {
  tag, children: [], textContent: '', append(...children) { this.children.push(...children); },
  set innerHTML(_) { throw new Error('Review HTML must never be interpreted'); },
}; } };
const text = node => [node.textContent, ...node.children.map(text)].join(' ');
const review = { reviewId: 'R1', productId: 'REAL', title: 'Saved title',
  text: '<img src=x onerror=alert(1)>', reviewerName: 'Customer', rating: 4,
  source: 'Walmart', date: '2026-10-10', verifiedPurchase: true,
  sourceUrl: 'https://www.walmart.com/reviews/product/16207314' };

test('renders collected review fields and safe source link as text', () => {
  const card = renderReview(review, 0, document);
  for (const value of ['Saved title', 'By Customer', '4 / 5', 'Walmart', '2026-10-10',
    'Verified purchase', review.text]) assert.ok(text(card).includes(value), value);
  const link = card.children.find(child => child.tag === 'a');
  assert.equal(link.href, review.sourceUrl);
  assert.equal(link.target, '_blank');
  assert.equal(link.rel, 'noopener noreferrer');
});

test('missing optional metadata preserves the written review without invented values', () => {
  const card = renderReview({text: 'Available feedback'}, 1, document);
  assert.match(text(card), /Review 2/);
  assert.match(text(card), /Available feedback/);
  assert.match(text(card), /Unavailable/);
  assert.ok(!text(card).includes('0 / 5'));
  assert.ok(!card.children.some(child => child.tag === 'a'));
});

test('false purchase verification differs from unavailable verification; zero rating is valid', () => {
  const card = renderReview({...review, verifiedPurchase: false, rating: 0}, 0, document);
  assert.match(text(card), /Not verified/);
  assert.match(text(card), /0 \/ 5/);
  assert.match(text(renderReview({...review, verifiedPurchase: null}, 0, document)), /Purchase verification Unavailable/);
});

for (const value of ['javascript:alert(1)', 'data:text/html,hello', '/relative',
  'https://name:password@example.com', '', null, 42]) {
  test(`unsafe or missing source URL is not rendered: ${value}`, () => {
    assert.equal(safeReviewSourceUrl(value), null);
    assert.ok(!renderReview({...review, sourceUrl:value}, 0, document).children.some(child => child.tag === 'a'));
  });
}
