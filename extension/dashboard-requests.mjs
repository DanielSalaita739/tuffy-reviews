import { createProductSelection } from "./product-selection.mjs";
import { createProductReviews } from "./product-reviews.mjs";
import { createProductAnalysis } from "./product-analysis.mjs";

// Selection intent is independent of the outcome of the product-details request.
// Search and saved-page entry both call selection.select(productId).
export function createDashboardRequests({ loadProduct, loadReviews, loadAnalysis, loadPricing }) {
  const details = createProductSelection(loadProduct);
  const intent = createProductSelection(id => ({ productId: id, productName: id }));
  let detailsDone = Promise.resolve();
  const selection = {
    getState: details.getState,
    subscribe: details.subscribe,
    select(productId) {
      detailsDone = details.select(productId);
      void intent.select(productId);
      return detailsDone;
    },
    clear() { intent.clear(); details.clear(); },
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
      if (!data || data.productId !== productId ||
          (data.price != null && (typeof data.price !== "number" || !Number.isFinite(data.price) || data.price < 0)) ||
          (data.currency != null && !/^[A-Z]{3}$/.test(data.currency))) {
        throw new Error("Pricing could not be confirmed for this product.");
      }
      update(data.price == null ? "empty" : "ready", productId,
        Object.freeze({ productId, price: data.price ?? null, currency: data.currency ?? null }));
    } catch (error) {
      if (current !== version) return;
      update(error?.status === 404 ? "empty" : "error", productId, null,
        error?.message || "Unable to load saved pricing.");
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
