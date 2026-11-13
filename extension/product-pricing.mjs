// Display model returned by GET /api/products/{productId}/pricing.
// Backend Price Tracking owns current/lowest calculations.
export function normalizePricing(data, productId) {
  const invalid = () => { throw new Error('Pricing could not be confirmed for this product.'); };
  const validPrice = value => value == null || (typeof value === 'number' && Number.isFinite(value) && value >= 0);
  const validCurrency = value => value == null || (typeof value === 'string' && /^[A-Z]{3}$/.test(value));
  if (!data || data.productId !== productId || !validPrice(data.price)
      || !validPrice(data.lowestPrice) || !validCurrency(data.currency)) invalid();
  if (data.history != null && !Array.isArray(data.history)) invalid();
  const history = (data.history ?? []).map(record => {
    if (!record || record.productId !== productId || !validPrice(record.price)
        || !validCurrency(record.currency) || typeof record.capturedAt !== 'string'
        || !/^\d{4}-\d{2}-\d{2}T/.test(record.capturedAt)
        || !Number.isFinite(Date.parse(record.capturedAt))) invalid();
    return Object.freeze({ productId, price: record.price ?? null,
      currency: record.currency ?? data.currency ?? null, capturedAt: record.capturedAt,
      retailer: typeof record.retailer === 'string' ? record.retailer : null });
  }).sort((a, b) => Date.parse(a.capturedAt) - Date.parse(b.capturedAt));
  // Never calculate lowest/current prices from history in the extension.
  return Object.freeze({ productId, price: data.price ?? null,
    lowestPrice: data.lowestPrice ?? null, currency: data.currency ?? null,
    history: Object.freeze(history) });
}

export function formatSavedPrice(price, currency) {
  if (price == null) return 'Unavailable';
  return currency ? `${new Intl.NumberFormat(undefined, {style:'currency', currency}).format(price)} (${currency})`
    : `${price.toFixed(2)} (currency unavailable)`;
}

export function renderSavedPricing(pricing, elements, document = globalThis.document) {
  const { currentPrice, lowestPrice, historyList, historyEmpty } = elements;
  currentPrice.textContent = formatSavedPrice(pricing.price, pricing.currency);
  lowestPrice.textContent = formatSavedPrice(pricing.lowestPrice, pricing.currency);
  historyList.replaceChildren(...pricing.history.map(record => {
    const item = document.createElement('li');
    // Preserve the recorded timestamp and offset rather than shifting its date.
    item.textContent = `${record.capturedAt} — ${formatSavedPrice(record.price, record.currency)}`
      + (record.retailer ? ` — ${record.retailer}` : '');
    return item;
  }));
  historyList.hidden = pricing.history.length === 0;
  historyEmpty.hidden = pricing.history.length > 0;
  historyEmpty.textContent = 'No saved price history is available for this product.';
}

// Every transition clears the previous product before showing the new state.
export function renderPricingState(state, elements, document = globalThis.document) {
  const { currentPrice, lowestPrice, historyList, historyEmpty, status, retry } = elements;
  currentPrice.textContent = 'Unavailable';
  lowestPrice.textContent = 'Unavailable';
  historyList.replaceChildren();
  historyList.hidden = true;
  historyEmpty.hidden = true;
  historyEmpty.textContent = '';
  retry.hidden = state.status !== 'error';
  retry.disabled = state.status === 'loading';
  status.textContent = state.status === 'loading' ? 'Loading saved pricing…'
    : state.status === 'empty' ? 'No saved pricing is available for this product.'
    : state.status === 'error' ? state.error || 'Unable to load saved pricing. Try again.'
    : state.status === 'ready' ? 'Available saved pricing loaded.'
    : 'Select a product to view pricing.';
  if (state.status === 'ready' && state.pricing) {
    renderSavedPricing(state.pricing, elements, document);
  }
}
