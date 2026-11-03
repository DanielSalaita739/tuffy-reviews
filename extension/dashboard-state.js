import { request } from "./api.js";
import { createDashboardRequests } from "./dashboard-requests.mjs";

const productPath = id => `/api/products/${encodeURIComponent(id)}`;
const dashboard = createDashboardRequests({
  loadProduct: id => request(productPath(id)),
  loadReviews: id => request(`${productPath(id)}/reviews`),
  loadAnalysis: id => request(`${productPath(id)}/analysis`),
  // The current API exposes saved price/currency on product details. A dedicated
  // pricing/history endpoint can replace this loader when that integration lands.
  loadPricing: id => request(productPath(id)),
});
export const productSelection = dashboard.selection;
export const productReviews = dashboard.reviews;
export const productAnalysis = dashboard.analysis;
export const productPricing = dashboard.pricing;
