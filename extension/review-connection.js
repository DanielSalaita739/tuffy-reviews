import { productReviews, productSelection } from "./dashboard-state.js";

const panel = document.getElementById("review-connection");
const status = document.getElementById("review-connection-status");
const retry = document.getElementById("review-connection-retry");
const reviewList = document.getElementById("saved-reviews-list");

function optionalText(value) {
  return typeof value === "string" ? value.trim() : "";
}

function renderReview(review, index) {
  const item = document.createElement("li");
  item.className = "card saved-review";

  const heading = document.createElement("h4");
  heading.textContent = optionalText(review.title) || `Review ${index + 1}`;

  const details = document.createElement("dl");
  details.className = "saved-review-details";
  const rating = Number.isFinite(review.rating) && review.rating >= 0 && review.rating <= 5
    ? `${review.rating} / 5` : "Unavailable";
  for (const [label, value] of [
    ["Rating", rating],
    ["Source", optionalText(review.source) || "Unavailable"],
    ["Date", optionalText(review.date) || "Unavailable"],
  ]) {
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    description.textContent = value;
    details.append(term, description);
  }

  const text = document.createElement("p");
  text.className = "saved-review-text";
  // Review content is untrusted text; never interpret it as HTML.
  text.textContent = optionalText(review.text) || "No written review provided.";

  item.append(heading);
  if (optionalText(review.reviewerName)) {
    const author = document.createElement("p");
    author.className = "muted saved-review-author";
    author.textContent = `By ${optionalText(review.reviewerName)}`;
    item.append(author);
  }
  item.append(details, text);
  return item;
}

productReviews.subscribe(state => {
  // Clear visible review cards immediately on loading, switching, Back, or errors.
  reviewList.replaceChildren();
  reviewList.hidden = state.status !== "ready";
  if (state.status === "ready") {
    reviewList.replaceChildren(...state.reviews.map(renderReview));
  }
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
