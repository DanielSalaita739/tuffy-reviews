import { searchProducts } from "./product-search.mjs";
import { request } from "./api.js";
import { getProductInsights, lowestPrice, trustMessage } from "./sprint2-dashboard.mjs";

const connectionText = document.getElementById("connection");
const connectionBadge = document.getElementById("connection-badge");
const checkButton = document.getElementById("check");
const resultList = document.getElementById("search-results-list");
const searchStatus = document.getElementById("search-status");
const tabs = [...document.querySelectorAll(".tab")];
const sections = [...document.querySelectorAll(".dashboard-section")];

const currencyFormatter = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

function setConnectionState(message, state = "") {
  connectionText.textContent = message;
  connectionBadge.classList.remove("connected", "error");

  if (state === "connected") {
    connectionBadge.textContent = "Connected";
    connectionBadge.classList.add("connected");
  } else if (state === "error") {
    connectionBadge.textContent = "Offline";
    connectionBadge.classList.add("error");
  } else {
    connectionBadge.textContent = "Checking...";
  }
}

async function checkConnection() {
  checkButton.disabled = true;
  setConnectionState("Checking connection...");

  try {
    const health = await request("/health");
    if (health.status !== "ok" || health.database !== "connected") {
      throw new Error("The API did not confirm the database connection.");
    }
    setConnectionState("Extension, API, and database connected.", "connected");
  } catch (error) {
    setConnectionState(error.message, "error");
  } finally {
    checkButton.disabled = false;
  }
}

function activateSection(sectionId) {
  tabs.forEach((tab) => {
    const active = tab.dataset.section === sectionId;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
  });
  sections.forEach((section) => section.classList.toggle("active", section.id === sectionId));
}

tabs.forEach((tab) => {
  tab.setAttribute("role", "tab");
  tab.addEventListener("click", () => activateSection(tab.dataset.section));
});

function formatPrice(value) {
  return value == null ? "Unavailable" : currencyFormatter.format(value);
}

function renderList(targetId, values, emptyMessage) {
  const list = document.getElementById(targetId);
  list.replaceChildren();
  const items = values.length ? values : [emptyMessage];
  items.forEach((value) => {
    const item = document.createElement("li");
    item.textContent = value;
    list.append(item);
  });
}

function renderSelectedProduct(product) {
  const insights = getProductInsights(product.productId);

  document.getElementById("reviews-empty").hidden = true;
  document.getElementById("reviews-results").hidden = false;
  document.getElementById("review-product-name").textContent = product.productName;
  document.getElementById("review-summary-text").textContent = insights.reviewSummary;
  renderList("pros-list", insights.pros, "No pros recorded yet.");
  renderList("cons-list", insights.cons, "No cons recorded yet.");

  document.getElementById("analysis-empty").hidden = true;
  document.getElementById("results-state").hidden = false;
  document.getElementById("error-state").hidden = true;
  document.getElementById("product-name").textContent = product.productName;
  document.getElementById("trust-score").textContent = insights.trustScore == null ? "N/A" : `${insights.trustScore}`;

  const warning = document.getElementById("review-warning");
  warning.hidden = false;
  warning.textContent = trustMessage(insights.trustScore, insights.suspiciousReviewPercentage);

  document.getElementById("current-price").textContent = formatPrice(product.price);
  document.getElementById("lowest-price").textContent = formatPrice(lowestPrice(insights.priceHistory));

  const historyList = document.getElementById("price-history-list");
  const historyEmpty = document.getElementById("price-history-empty");
  historyList.replaceChildren();

  if (insights.priceHistory.length) {
    historyEmpty.hidden = true;
    historyList.hidden = false;
    insights.priceHistory.forEach((price, index) => {
      const item = document.createElement("li");
      item.textContent = `Observation ${index + 1}: ${formatPrice(price)}`;
      historyList.append(item);
    });
  } else {
    historyList.hidden = true;
    historyEmpty.hidden = false;
    historyEmpty.textContent = "No sample price history is available for this product.";
  }

  searchStatus.textContent = `${product.productName} selected. Review, analysis, and pricing tabs are ready.`;
}

function renderProduct(product) {
  const item = document.createElement("article");
  item.className = "search-result-card";

  const row = document.createElement("div");
  row.className = "search-result-row";

  const image = document.createElement("img");
  image.src = product.image;
  image.alt = "";
  image.width = 56;
  image.height = 56;

  const details = document.createElement("div");
  details.className = "search-result-details";

  const name = document.createElement("h3");
  name.textContent = product.productName;

  const retailer = document.createElement("p");
  retailer.textContent = product.retailer || "Retailer unavailable";

  const price = document.createElement("p");
  price.textContent = product.price == null ? "Price unavailable" : formatPrice(product.price);

  const rating = document.createElement("p");
  rating.textContent = product.rating == null ? "Rating unavailable" : `Rating: ${product.rating} / 5`;

  details.append(name, retailer, price, rating);
  row.append(image, details);

  const selectButton = document.createElement("button");
  selectButton.type = "button";
  selectButton.className = "select-product";
  selectButton.textContent = "View insights";
  selectButton.addEventListener("click", () => renderSelectedProduct(product));

  item.append(row, selectButton);
  return item;
}

document.getElementById("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  resultList.replaceChildren();

  const input = document.getElementById("search-query");
  input.removeAttribute("aria-invalid");

  try {
    const matches = searchProducts(input.value);
    resultList.replaceChildren(...matches.map(renderProduct));
    searchStatus.textContent = matches.length
      ? `${matches.length} sample product${matches.length === 1 ? "" : "s"} found. Select one to load Sprint 2 insights.`
      : "No sample products match. Try headphones or keyboard.";
  } catch (error) {
    input.setAttribute("aria-invalid", "true");
    searchStatus.textContent = error.message;
  }
});

checkButton.addEventListener("click", checkConnection);
void checkConnection();
