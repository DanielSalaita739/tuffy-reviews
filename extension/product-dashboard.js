import { productSelection } from "./dashboard-state.js";

let renderProduct;
let showSection;
const input = document.getElementById("search-query");

export function openSelectedProduct(productId, trigger) {
  lastResultButton = trigger;
  showSection("product-section");
  void productSelection.select(productId);
  detailHeading.focus();
}

const searchPanel = document.getElementById("product-search");
const detailPanel = document.getElementById("selected-product");
const detailHeading = document.getElementById("selected-product-heading");
const detailStatus = document.getElementById("product-detail-status");
const detailContent = document.getElementById("product-detail-content");
const detailRetry = document.getElementById("product-detail-retry");
const selectedContext = document.getElementById("selected-product-context");
let lastResultButton = null;

export function initializeProductDashboard(options) {
  renderProduct = options.renderProduct;
  showSection = options.showSection;
  productSelection.subscribe(state => {
    const selected = state.status !== "idle";
    searchPanel.hidden = selected;
    detailPanel.hidden = !selected;
    detailContent.replaceChildren();
    detailContent.setAttribute("aria-busy", String(state.status === "loading"));
    detailRetry.hidden = state.status !== "error" || state.unavailable;
    selectedContext.hidden = !selected;
    selectedContext.textContent = state.product
      ? `Selected product: ${state.product.productName}`
      : selected ? "Product details unavailable" : "";
    detailHeading.textContent = state.product?.productName || "Product details";
    if (state.status === "loading") {
      selectedContext.textContent = "Loading selected product…";
      detailStatus.textContent = "Loading product…";
    } else if (state.status === "ready") {
      detailStatus.textContent = "Product details loaded.";
      detailContent.append(renderProduct(state.product, false));
    } else if (state.status === "error") {
      detailStatus.textContent = state.unavailable
        ? "This product is no longer available. Return to search results and search again."
        : state.error;
    } else {
      detailStatus.textContent = "";
    }
  });
}

document.getElementById("back-to-results").addEventListener("click", () => {
  productSelection.clear();
  showSection("product-section");
  if (lastResultButton?.isConnected) lastResultButton.focus();
  else input.focus();
});
detailRetry.addEventListener("click", () => {
  const { productId } = productSelection.getState();
  if (productId !== null) void productSelection.select(productId);
});
