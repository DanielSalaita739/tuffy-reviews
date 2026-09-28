import { request } from "./api.js";
import { createProductSelection } from "./product-selection.mjs";

// Other dashboard sections can subscribe to the same selected Product ID/data.
export const productSelection = createProductSelection(
  productId => request(`/api/products/${encodeURIComponent(productId)}`),
);
