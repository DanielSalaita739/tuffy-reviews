// Popup-lifetime selection state. Subscribers receive cleared data before each load.
export function createProductSelection(loadProduct) {
  let version = 0;
  let state = Object.freeze({ status: "idle", productId: null, product: null, error: null, unavailable: false });
  const listeners = new Set();
  function update(next) {
    state = Object.freeze(next);
    listeners.forEach(listener => listener(state));
  }
  return {
    getState: () => state,
    subscribe(listener) {
      listeners.add(listener);
      listener(state);
      return () => listeners.delete(listener);
    },
    clear() {
      version++;
      update({ status: "idle", productId: null, product: null, error: null, unavailable: false });
    },
    async select(productId) {
      const current = ++version;
      update({ status: "loading", productId, product: null, error: null, unavailable: false });
      try {
        const product = await loadProduct(productId);
        if (current !== version) return;
        if (!product || product.productId !== productId || typeof product.productName !== "string") {
          throw new Error("The product details could not be confirmed. Please try again.");
        }
        update({ status: "ready", productId, product: Object.freeze({ ...product }), error: null, unavailable: false });
      } catch (error) {
        if (current !== version) return;
        update({ status: "error", productId, product: null, error: error.message, unavailable: error.status === 404 });
      }
    },
  };
}
