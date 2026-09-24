import { request } from "./api.js";

const status = document.getElementById("connection");
const button = document.getElementById("check");
const connectionBadge = document.getElementById("connection-badge");

async function checkConnection() {
  button.disabled = true;
  status.textContent = "Checking connection…";
  connectionBadge.textContent = "Checking…";
  connectionBadge.className = "status-badge";
  try {
    const health = await request("/health");
    if (health.status !== "ok" || health.database !== "connected") {
      throw new Error("The API did not confirm the database connection.");
    }
    status.textContent = "Extension, API, and database connected.";
    connectionBadge.textContent = "Connected";
    connectionBadge.className = "status-badge connected";
  } catch (error) {
    status.textContent = error.message;
    connectionBadge.textContent = "Unavailable";
    connectionBadge.className = "status-badge error";
  } finally {
    button.disabled = false;
  }
}

button.addEventListener("click", checkConnection);
void checkConnection();

const resultList = document.getElementById("search-results-list");
const searchStatus = document.getElementById("search-status");
const input = document.getElementById("search-query");
const retryButton = document.getElementById("search-retry");
let searchVersion = 0;

function renderProduct(product) {
  const item = document.createElement("li");
  item.className = "search-result-card";
  const image = document.createElement("img");
  image.alt = "";
  image.width = 56;
  image.height = 56;
  const placeholder = document.createElement("span");
  placeholder.className = "search-image-placeholder";
  placeholder.textContent = "No image";
  let imageUrl;
  try {
    const candidate = new URL(product.image, location.href);
    if (product.image && ["https:", "chrome-extension:"].includes(candidate.protocol)) imageUrl = candidate.href;
  } catch { /* Missing or invalid images use the placeholder. */ }
  if (imageUrl) {
    image.addEventListener("error", () => image.replaceWith(placeholder), { once: true });
    image.src = imageUrl;
  }
  const details = document.createElement("div");
  const name = document.createElement("h4");
  name.textContent = product.productName;
  const retailer = document.createElement("p");
  retailer.textContent = product.retailer || "Retailer unavailable";
  const price = document.createElement("p");
  price.textContent = "Price unavailable";
  if (Number.isFinite(product.price) && product.currency) {
    try {
      price.textContent = new Intl.NumberFormat("en-US", { style: "currency", currency: product.currency }).format(product.price);
    } catch { /* Keep the unavailable message for an invalid currency. */ }
  }
  const rating = document.createElement("p");
  rating.textContent = product.rating == null ? "Rating unavailable" : `Rating: ${product.rating} / 5`;
  details.append(name, retailer, price, rating);
  if (product.isDemo) {
    const demo = document.createElement("p");
    demo.textContent = "Sample product";
    details.append(demo);
  }
  item.append(imageUrl ? image : placeholder, details);
  return item;
}

async function search() {
  const version = ++searchVersion;
  const query = input.value.trim();
  resultList.replaceChildren();
  retryButton.hidden = true;
  input.removeAttribute("aria-invalid");
  resultList.setAttribute("aria-busy", "false");
  if (!query || query.length > 500) {
    input.setAttribute("aria-invalid", "true");
    searchStatus.textContent = !query ? "Enter a product name or link." : "Use a product name or link of 500 characters or fewer.";
    return;
  }
  searchStatus.textContent = "Searching…";
  resultList.setAttribute("aria-busy", "true");
  try {
    const matches = await request(`/api/products?q=${encodeURIComponent(query)}`);
    if (version !== searchVersion) return;
    if (!Array.isArray(matches)) throw new Error("Search results could not be loaded. Try again.");
    resultList.replaceChildren(...matches.map(renderProduct));
    searchStatus.textContent = matches.length
      ? `${matches.length} product${matches.length === 1 ? "" : "s"} found.`
      : "No matching products found. Try another name or a saved product link.";
  } catch (error) {
    if (version !== searchVersion) return;
    searchStatus.textContent = error.message;
    if (error.status === 400 || error.status === 422) input.setAttribute("aria-invalid", "true");
    else retryButton.hidden = false;
  } finally {
    if (version === searchVersion) resultList.setAttribute("aria-busy", "false");
  }
}

document.getElementById("search-form").addEventListener("submit", event => {
  event.preventDefault();
  void search();
});
retryButton.addEventListener("click", () => void search());
// Editing the query invalidates a pending response and any previous results.
input.addEventListener("input", () => {
  searchVersion++;
  resultList.replaceChildren();
  resultList.setAttribute("aria-busy", "false");
  retryButton.hidden = true;
  input.removeAttribute("aria-invalid");
  searchStatus.textContent = "Your search results will appear here.";
});
