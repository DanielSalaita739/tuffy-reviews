import { renderReview } from "./saved-review-display.mjs";
import { productReviews, productSelection } from "./dashboard-state.js";

const panel = document.getElementById("review-connection");
const status = document.getElementById("review-connection-status");
const retry = document.getElementById("review-connection-retry");
const reviewList = document.getElementById("saved-reviews-list");

productReviews.subscribe(state => {
  // Clear visible review cards immediately on loading, switching, Back, or errors.
  reviewList.replaceChildren();
  reviewList.hidden = state.status !== "ready";
  if (state.status === "ready") {
    reviewList.replaceChildren(...state.reviews.map((review, index) => renderReview(review, index)));
  }
  panel.setAttribute("aria-busy", String(state.status === "loading" || state.status === "waiting"));
  retry.hidden = state.status !== "error" || !productSelection.getState().productId;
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
