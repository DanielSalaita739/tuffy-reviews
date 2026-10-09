// Match the tab URL to a saved record; page text and prices are not product IDs.
export function isSupportedProductPage(value) {
  try {
    const url = new URL(value);
    return ["http:", "https:"].includes(url.protocol)
      && ["walmart.com", "www.walmart.com"].includes(url.hostname)
      && !url.username && !url.password && !url.port
      && /^\/ip\/(?:[^/]+\/)?[0-9]+\/?$/.test(url.pathname);
  } catch {
    return false;
  }
}

export async function readActiveProductPage(tabs = globalThis.chrome?.tabs) {
  if (!tabs?.query) {
    throw new Error("Open TuffyReviews from the browser extension to connect the current page.");
  }
  const [tab] = await tabs.query({ active: true, currentWindow: true });
  return tab?.pendingUrl || tab?.url || "";
}

export function createSavedPageConnection({ readPage, findProducts, selection, openProduct, onState }) {
  let version = 0;
  return {
    async load() {
      const current = ++version;
      // Existing dashboard subscribers clear reviews, analysis, and pricing too.
      selection.clear();
      const initialSelection = selection.getState();
      onState({ status: "loading" });
      try {
        const pageUrl = await readPage();
        if (current !== version) return;
        if (!isSupportedProductPage(pageUrl)) {
          throw new Error("This page is not supported yet. Open a Walmart product page or use saved-product search below.");
        }
        const products = await findProducts(pageUrl);
        if (current !== version) return;
        if (!Array.isArray(products)) {
          throw new Error("The saved product could not be confirmed. Please try Refresh again.");
        }
        if (!products.length || (products.length === 1 && products[0]?.isDemo === true)) {
          throw new Error("This product or link variation has not been saved yet. Try its saved product link or use saved-product search below.");
        }
        if (products.length !== 1) {
          throw new Error("More than one saved record matches this page. Use saved-product search to choose the correct record.");
        }
        const product = products[0];
        if (!product || typeof product.productId !== "string" || !product.productId
            || product.productId === "active-page" || typeof product.productName !== "string") {
          throw new Error("The saved product could not be confirmed. Please try Refresh again.");
        }
        onState({ status: "ready", product });
        // A delayed page lookup must not override a search selection or Back.
        if (selection.getState() === initialSelection) openProduct(product.productId);
      } catch (error) {
        if (current !== version) return;
        onState({ status: "error", error: error.message || "Unable to connect this page to a saved product." });
      }
    },
  };
}

export function watchProductPageChanges(reload, tabs = globalThis.chrome?.tabs) {
  const updated = (_id, change, tab) => {
    if (tab.active && change.url) reload();
  };
  const activated = () => reload();
  tabs?.onUpdated?.addListener(updated);
  tabs?.onActivated?.addListener(activated);
  return () => {
    tabs?.onUpdated?.removeListener(updated);
    tabs?.onActivated?.removeListener(activated);
  };
}
