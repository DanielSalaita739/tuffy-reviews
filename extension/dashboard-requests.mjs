import { normalizePricing } from "./product-pricing.mjs";
import { createProductSelection } from "./product-selection.mjs";
import { createProductReviews } from "./product-reviews.mjs";
import { createProductAnalysis } from "./product-analysis.mjs";

// Selection intent is independent of the outcome of the product-details request.
// Search and saved-page entry both call selection.select(productId).
export function createDashboardRequests({ loadProduct, loadReviews, loadAnalysis, loadPricing, onSelectionChange = () => {} }) {
  const details = createProductSelection(loadProduct);
  const intent = createProductSelection(id => ({ productId: id, productName: id }));
  let detailsDone = Promise.resolve();
  const selection = {
    getState: details.getState,
    subscribe: details.subscribe,
    // Refresh details without changing selection intent or duplicating section loads.
    subscribeIntent: intent.subscribe,
    retry() {
      const selected = intent.getState();
      if (selected.status !== "ready") return;
      detailsDone = details.select(selected.productId);
      return detailsDone;
    },
    select(productId) {
      onSelectionChange(productId);
      detailsDone = details.select(productId);
      void intent.select(productId);
      return detailsDone;
    },
    clear() { onSelectionChange(null); intent.clear(); details.clear(); },
  };
  const reviews = createProductReviews(intent, loadReviews);
  const analysis = createProductAnalysis(intent, loadAnalysis, async productId => {
    // Only sample analysis needs confirmed demo metadata. Real analysis can load
    // even when the details endpoint is unavailable.
    await detailsDone;
    const current = details.getState();
    return current.productId === productId && current.product?.isDemo === true;
  });
  const pricing = createProductPricing(intent, loadPricing);
  return { selection, reviews, analysis, pricing };
}

export function createProductPricing(selection, loadPricing) {
  let version = 0;
  let disposed = false;
  let state = Object.freeze({ status: "idle", productId: null, pricing: null, error: null });
  const listeners = new Set();
  function update(status, productId, pricing = null, error = null) {
    state = Object.freeze({ status, productId, pricing, error });
    listeners.forEach(listener => listener(state));
  }
  async function load(productId) {
    const current = ++version;
    update("loading", productId);
    try {
      const data = await loadPricing(productId);
      if (current !== version) return;
      const pricing = normalizePricing(data, productId);
      const available = pricing.price != null || pricing.lowestPrice != null || pricing.history.length > 0;
      update(available ? "ready" : "empty", productId, pricing);
    } catch (error) {
      if (current !== version) return;
      const missing = error?.status === 404;
      const message = error?.status >= 500
        ? "The pricing service is unavailable. Try again."
        : "Unable to load saved pricing. Check the backend connection and try again.";
      update(missing ? "empty" : "error", productId, null, missing ? null : message);
    }
  }
  const unsubscribe = selection.subscribe(selected => {
    version++;
    if (selected.status === "ready") void load(selected.productId);
    else update(selected.status === "loading" ? "loading" : "idle", selected.productId);
  });
  return {
    getState: () => state,
    subscribe(listener) { listeners.add(listener); listener(state); return () => listeners.delete(listener); },
    retry() {
      const selected = selection.getState();
      if (!disposed && selected.status === "ready") return load(selected.productId);
    },
    dispose() { disposed = true; version++; unsubscribe(); listeners.clear(); },
  };
}
