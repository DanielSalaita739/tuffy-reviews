// Shared review state follows the selected product for this popup's lifetime.
export function createProductReviews(selection, loadReviews) {
  let version = 0;
  let disposed = false;
  let state = Object.freeze({ status: "idle", productId: null, reviews: Object.freeze([]), error: null });
  const listeners = new Set();
  function update(status, productId, reviews = [], error = null) {
    state = Object.freeze({ status, productId, reviews: Object.freeze(reviews), error });
    listeners.forEach(listener => listener(state));
  }
  async function load(productId) {
    const current = ++version;
    update("loading", productId);
    try {
      const data = await loadReviews(productId);
      if (current !== version) return;
      if (!data || data.productId !== productId || !Array.isArray(data.reviews)
          || data.reviews.some(review => !review || review.productId !== productId
            || typeof review.reviewId !== "string" || !review.reviewId
            || typeof review.text !== "string")) {
        throw new Error("The reviews could not be confirmed for this product. Please try again.");
      }
      const reviews = data.reviews.map(review => Object.freeze({ ...review }));
      update(reviews.length ? "ready" : "empty", productId, reviews);
    } catch (error) {
      if (current !== version) return;
      update("error", productId, [], error?.message || "Unable to load reviews. Please try again.");
    }
  }
  const unsubscribe = selection.subscribe(selected => {
    version++;
    if (selected.status === "ready") {
      void load(selected.productId);
    } else if (selected.status === "loading") {
      update("waiting", selected.productId);
    } else if (selected.status === "error") {
      update("error", selected.productId, [], "Reviews are unavailable because the product could not be loaded.");
    } else {
      update("idle", null);
    }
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
      if (!disposed && selected.status === "ready") return load(selected.productId);
    },
    dispose() {
      disposed = true;
      version++;
      unsubscribe();
      listeners.clear();
    },
  };
}
