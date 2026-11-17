import { request, apiClient } from "./api.js";
import { createDashboardRequests } from "./dashboard-requests.mjs";

const productPath = id => `/api/products/${encodeURIComponent(id)}`;
apiClient.setSelectedProduct(null);
const dashboard = createDashboardRequests({
  onSelectionChange: id => apiClient.setSelectedProduct(id),
  loadProduct: id => request(productPath(id)),
  loadReviews: id => request(`${productPath(id)}/reviews`),
  loadAnalysis: id => request(`${productPath(id)}/analysis`),
  loadPricing: id => request(`${productPath(id)}/pricing`),
});
export const productSelection = dashboard.selection;
export const productReviews = dashboard.reviews;
export const productAnalysis = dashboard.analysis;
export const productPricing = dashboard.pricing;
