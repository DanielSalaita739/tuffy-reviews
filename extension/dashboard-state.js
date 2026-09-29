import { request } from "./api.js";
import { createProductReviews } from "./product-reviews.mjs";
import { createProductSelection } from "./product-selection.mjs";

// Other dashboard sections can subscribe to the same selected Product ID/data.
export const productSelection = createProductSelection(
  productId => request(`/api/products/${encodeURIComponent(productId)}`),
);

// Reviews are cleared as soon as selection changes, before the next request.
export const productReviews = createProductReviews(
  productSelection,
  productId => request(`/api/products/${encodeURIComponent(productId)}/reviews`),
);
