import { productReviews, productSelection } from "./dashboard-state.js";

const panel = document.getElementById("review-connection");
const status = document.getElementById("review-connection-status");
const retry = document.getElementById("review-connection-retry");

productReviews.subscribe(state => {
  panel.setAttribute("aria-busy", String(state.status === "loading" || state.status === "waiting"));
  retry.hidden = state.status !== "error" || productSelection.getState().status !== "ready";
  switch (state.status) {
    case "waiting":
      status.textContent = "Waiting for the selected product to load.";
      break;
    case "loading":
      status.textContent = "Loading saved reviews…";
      break;
    case "ready":
      status.textContent = `${state.reviews.length} saved review${state.reviews.length === 1 ? "" : "s"} loaded for this product.`;
      break;
    case "empty":
      status.textContent = "No reviews saved for this product yet.";
      break;
    case "error":
      status.textContent = `Reviews could not be loaded. ${state.error}`;
      break;
    default:
      status.textContent = "Select a product to load its saved reviews.";
  }
});
retry.addEventListener("click", () => void productReviews.retry());
