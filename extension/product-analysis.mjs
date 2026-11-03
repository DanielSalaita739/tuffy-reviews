import { normalizeAnalysis } from "./analysis-data.mjs";

// Analysis loads independently of reviews, but follows the same selected ID.
export function createProductAnalysis(selection, loadAnalysis, confirmSample) {
  let version = 0;
  let disposed = false;
  let state = Object.freeze({ status: "idle", productId: null, analysis: null, error: null });
  const listeners = new Set();
  function update(status, productId, analysis = null, error = null) {
    state = Object.freeze({ status, productId, analysis, error });
    listeners.forEach(listener => listener(state));
  }
  async function load(selected) {
    const current = ++version;
    const productId = selected.productId;
    update("loading", productId);
    try {
      const data = await loadAnalysis(productId);
      if (current !== version) return;
      const analysis = normalizeAnalysis(data, productId);
      const sampleAllowed = analysis.isSample !== true || (confirmSample
        ? await confirmSample(productId) : selected.product.isDemo === true);
      if (current !== version) return;
      if (!sampleAllowed) {
        throw new Error("Sample analysis cannot be shown for this real product. Its collected-review analysis is not available yet.");
      }
      update("ready", productId, Object.freeze(analysis));
    } catch (error) {
      if (current !== version) return;
      update(error.status === 404 ? "empty" : "error", productId, null,
        error.message || "Unable to load analysis. Please try again.");
    }
  }
  const unsubscribe = selection.subscribe(selected => {
    version++;
    if (selected.status === "ready") void load(selected);
    else if (selected.status === "loading") update("waiting", selected.productId);
    else if (selected.status === "error") {
      update("error", selected.productId, null, "Analysis is unavailable because the product could not be loaded.");
    } else update("idle", null);
  });
  return {
    getState: () => state,
    subscribe(listener) {
      listeners.add(listener);
      listener(state);
      return () => listeners.delete(listener);
    },
    retry() {
      const selected = selection.getState();
      if (!disposed && selected.status === "ready") return load(selected);
    },
    dispose() {
      disposed = true;
      version++;
      unsubscribe();
      listeners.clear();
    },
  };
}

export function reviewCountSummary(reviews, analysis) {
  if (!reviews.productId || reviews.productId !== analysis.productId) return "";
  const saved = ["ready", "empty"].includes(reviews.status) ? reviews.reviews.length : null;
  const analyzed = analysis.status === "ready" ? analysis.analysis.totalReviews : null;
  const savedText = saved ?? (reviews.status === "loading" ? "loading" : "unavailable");
  const analyzedText = analyzed ?? (analysis.status === "loading" ? "loading" : "unavailable");
  const different = saved != null && analyzed != null && saved !== analyzed;
  return `Saved reviews: ${savedText}. Reviews used in analysis: ${analyzedText}.`
    + (different ? " The analysis reports a different count from the saved review list." : "");
}
