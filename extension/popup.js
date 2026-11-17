import { renderAnalysisExplanations } from "./analysis-explanations.mjs";
import { renderPricingState } from "./product-pricing.mjs";
import { createProductRefresh, bindProductRefresh } from "./product-refresh.mjs";
import "./review-connection.js";
import { request, apiClient } from "./api.js";
import { bindConnectionStatus } from "./api-client.mjs";
import { normalizeAnalysis, analysisWarnings } from "./analysis-data.mjs";
import { createSavedPageConnection, readActiveProductPage, watchProductPageChanges } from "./saved-page-product.mjs";


import {
  getProductInsights,
  hasDemoInsights,
  trustMessage
} from "./sprint2-dashboard.mjs";

import { productSelection, productReviews, productAnalysis, productPricing } from "./dashboard-state.js";
import { reviewCountSummary } from "./product-analysis.mjs";

import {
  initializeProductDashboard,
  openSelectedProduct
} from "./product-dashboard.js";


/* =========================================================
   SYSTEM CONNECTION
   ========================================================= */

const status =
  document.getElementById("connection");

const button =
  document.getElementById("check");

const connectionBadge =
  document.getElementById("connection-badge");


bindConnectionStatus(apiClient, connectionBadge, status);

async function checkConnection() {
  button.disabled = true;
  button.textContent = "Checking…";
  try {
    await request("/health");
  } catch {
    // The shared API client has already published the connection failure.
  } finally {
    button.disabled = false;
    button.textContent = "Check";
  }
}

button.addEventListener(
  "click",
  checkConnection
);

void checkConnection();


/* =========================================================
   DASHBOARD TAB NAVIGATION
   ========================================================= */

const tabs =
  document.querySelectorAll(".tab");

const dashboardSections =
  document.querySelectorAll(
    ".dashboard-section"
  );


function showSection(sectionId) {
  tabs.forEach((tab) => {
    const active =
      tab.dataset.section === sectionId;

    tab.classList.toggle(
      "active",
      active
    );

    if (active) {
      tab.setAttribute(
        "aria-current",
        "page"
      );
    } else {
      tab.removeAttribute(
        "aria-current"
      );
    }
  });

  dashboardSections.forEach(
    (section) => {
      section.classList.toggle(
        "active",
        section.id === sectionId
      );
    }
  );
}


tabs.forEach((tab) => {
  tab.addEventListener(
    "click",
    () =>
      showSection(
        tab.dataset.section
      )
  );
});


showSection("product-section");


/* =========================================================
   SPRINT 2 · ACTIVE PAGE PRODUCT DETECTION
   ========================================================= */

const currentPageLoading =
  document.getElementById(
    "current-page-loading"
  );

const currentPageResult =
  document.getElementById(
    "current-page-result"
  );

const currentPageCard =
  document.getElementById(
    "current-page-card"
  );

const currentPageError =
  document.getElementById(
    "current-page-error"
  );

const currentPageErrorMessage =
  document.getElementById(
    "current-page-error-message"
  );

const refreshCurrentPageButton =
  document.getElementById(
    "refresh-current-page"
  );


function showCurrentPageState(state) {
  currentPageLoading.hidden =
    state !== "loading";

  currentPageResult.hidden =
    state !== "ready";

  currentPageError.hidden =
    state !== "error";

  refreshCurrentPageButton.disabled =
    state === "loading";
}


const savedPageConnection = createSavedPageConnection({
  readPage: readActiveProductPage,
  findProducts: url => request(`/api/products?q=${encodeURIComponent(url)}`),
  selection: productSelection,
  openProduct: id => openSelectedProduct(id, refreshCurrentPageButton),
  onState(state) {
    currentPageCard.replaceChildren();
    currentPageErrorMessage.textContent = state.error || "";
    if (state.status === "ready") {
      currentPageCard.append(renderProduct(state.product, true, { compact: true }));
    }
    showCurrentPageState(state.status);
  },
});

function loadCurrentPageProduct() {
  return savedPageConnection.load();
}


refreshCurrentPageButton.addEventListener(
  "click",
  () => {
    void loadCurrentPageProduct();
  }
);


/* =========================================================
   PRODUCT SEARCH
   ========================================================= */

const resultList =
  document.getElementById(
    "search-results-list"
  );

const searchStatus =
  document.getElementById(
    "search-status"
  );

const input =
  document.getElementById(
    "search-query"
  );

const retryButton =
  document.getElementById(
    "search-retry"
  );

let searchVersion = 0;


function renderProduct(
  product,
  selectable = true,
  options = {}
) {
  const compact =
    options.compact === true;
  const item =
    document.createElement("li");

  item.className =
    selectable
      ? "search-result-card"
      : "product-detail-card";


  /* Product image */

  const image =
    document.createElement("img");

  image.alt = "";
  image.width = 56;
  image.height = 56;


  const placeholder =
    document.createElement("span");

  placeholder.className =
    "search-image-placeholder";

  placeholder.textContent =
    "No image";

  let imageUrl;

  try {
    const candidate =
      new URL(
        product.image,
        location.href
      );

    if (
      product.image &&
      [
        "https:",
        "chrome-extension:"
      ].includes(
        candidate.protocol
      )
    ) {
      imageUrl =
        candidate.href;
    }
  } catch {
    /*
     * Missing or invalid images use
     * the placeholder.
     */
  }


  if (imageUrl) {
    image.addEventListener(
      "error",
      () =>
        image.replaceWith(
          placeholder
        ),
      { once: true }
    );

    image.src =
      imageUrl;
  }


  /* Product details */

  const details =
    document.createElement("div");

  details.className =
    "search-result-details";


  const name =
    document.createElement("h4");


  if (selectable) {
    const open =
      document.createElement(
        "button"
      );

    open.type =
      "button";

    open.className =
      "open-product";

    open.textContent =
      product.productName;

    open.setAttribute(
      "aria-label",
      `Open ${product.productName}`
    );

    open.addEventListener(
      "click",
      () =>
        openSelectedProduct(
          product.productId,
          open
        )
    );

    name.append(open);
  } else {
    name.textContent =
      product.productName;
  }


  const retailer =
    document.createElement("p");

  retailer.textContent =
    product.retailer ||
    "Retailer unavailable";


  const price =
    document.createElement("p");

  price.textContent =
    "Price unavailable";


  if (
    Number.isFinite(
      product.price
    ) &&
    product.currency
  ) {
    try {
      price.textContent =
        new Intl.NumberFormat(
          "en-US",
          {
            style: "currency",
            currency:
              product.currency
          }
        ).format(
          product.price
        );
    } catch {
      /*
       * Keep unavailable message
       * for invalid currency.
       */
    }
  }


  details.append(
    name,
    retailer,
    price
  );


  if (!compact) {
    const rating =
      document.createElement("p");

    rating.textContent =
      product.rating == null
        ? "Rating unavailable"
        : `Rating: ${product.rating} / 5`;

    details.append(rating);
  }


  if (!selectable && !compact) {
    const extraFields = [
      [
        "Product ID",
        product.productId
      ],
      [
        "Brand",
        product.brand
      ],
      [
        "Product link",
        product.productUrl
      ]
    ];


    for (
      const [label, value]
      of extraFields
    ) {
      const field =
        document.createElement("p");

      field.textContent =
        `${label}: ${value ||
        "Unavailable"
        }`;

      details.append(field);
    }
  }


  if (product.isDemo) {
    const demo =
      document.createElement("p");

    demo.textContent =
      "Sample product";

    details.append(demo);
  }


  item.append(
    imageUrl
      ? image
      : placeholder,
    details
  );

  return item;
}


async function search() {
  const version =
    ++searchVersion;

  const query =
    input.value.trim();

  resultList.replaceChildren();

  retryButton.hidden =
    true;

  input.removeAttribute(
    "aria-invalid"
  );

  resultList.setAttribute(
    "aria-busy",
    "false"
  );


  if (
    !query ||
    query.length > 500
  ) {
    input.setAttribute(
      "aria-invalid",
      "true"
    );

    searchStatus.textContent =
      !query
        ? "Enter a product name or link."
        : "Use a product name or link of 500 characters or fewer.";

    return;
  }


  searchStatus.textContent =
    "Searching…";

  resultList.setAttribute(
    "aria-busy",
    "true"
  );


  try {
    const matches =
      await request(
        `/api/products?q=${encodeURIComponent(
          query
        )}`
      );


    if (
      version !==
      searchVersion
    ) {
      return;
    }


    if (
      !Array.isArray(matches)
    ) {
      throw new Error(
        "Search results could not be loaded. Try again."
      );
    }


    resultList.replaceChildren(
      ...matches.map(
        (product) =>
          renderProduct(
            product
          )
      )
    );


    searchStatus.textContent =
      matches.length
        ? `${matches.length} product${matches.length === 1
          ? ""
          : "s"
        } found.`
        : "No matching products found. Try another name or a saved product link.";
  } catch (error) {
    if (
      version !==
      searchVersion
    ) {
      return;
    }


    searchStatus.textContent =
      error.message ||
      "Search could not be completed.";


    if (
      error.status === 400 ||
      error.status === 422
    ) {
      input.setAttribute(
        "aria-invalid",
        "true"
      );
    } else {
      retryButton.hidden =
        false;
    }
  } finally {
    if (
      version ===
      searchVersion
    ) {
      resultList.setAttribute(
        "aria-busy",
        "false"
      );
    }
  }
}


document
  .getElementById(
    "search-form"
  )
  .addEventListener(
    "submit",
    (event) => {
      event.preventDefault();

      void search();
    }
  );


retryButton.addEventListener(
  "click",
  () => void search()
);


input.addEventListener(
  "input",
  () => {
    searchVersion++;

    resultList.replaceChildren();

    resultList.setAttribute(
      "aria-busy",
      "false"
    );

    retryButton.hidden =
      true;

    input.removeAttribute(
      "aria-invalid"
    );

    searchStatus.textContent =
      "Your search results will appear here.";
  }
);


/* =========================================================
   REVIEW INTELLIGENCE DOM ELEMENTS
   ========================================================= */

const analysisLoading =
  document.getElementById(
    "loading-state"
  );

const analysisResults =
  document.getElementById(
    "results-state"
  );

const analysisEmpty =
  document.getElementById(
    "analysis-empty"
  );

const analysisError =
  document.getElementById(
    "error-state"
  );


const analysisProductName =
  document.getElementById(
    "product-name"
  );

const trustScoreBadge =
  document.getElementById(
    "trust-score"
  );

const reviewWarning =
  document.getElementById(
    "review-warning"
  );

const errorMessage =
  document.getElementById(
    "error-message"
  );

const analysisRetryButton =
  document.getElementById(
    "retry-review"
  );


const reviewsLoading =
  document.getElementById(
    "reviews-loading"
  );

const reviewsResults =
  document.getElementById(
    "reviews-results"
  );

const reviewsEmpty =
  document.getElementById(
    "reviews-empty"
  );


const reviewProductName =
  document.getElementById(
    "review-product-name"
  );

const reviewSummaryText =
  document.getElementById(
    "review-summary-text"
  );

const prosList =
  document.getElementById(
    "pros-list"
  );

const consList =
  document.getElementById(
    "cons-list"
  );


const currentPrice =
  document.getElementById(
    "current-price"
  );

const lowestPriceElement =
  document.getElementById(
    "lowest-price"
  );

const bestDealScoreElement =
  document.getElementById("best-deal-score");

const bestDealStatusElement =
  document.getElementById("best-deal-status");

const priceHistoryList =
  document.getElementById(
    "price-history-list"
  );

const priceHistoryEmpty =
  document.getElementById(
    "price-history-empty"
  );


/* =========================================================
   REVIEW INTELLIGENCE STATE MANAGEMENT
   ========================================================= */

function showAnalysisState(state) {
  analysisLoading.hidden =
    state !== "loading";

  analysisResults.hidden =
    state !== "success";

  analysisEmpty.hidden =
    state !== "empty";

  analysisError.hidden =
    state !== "error";
}


function showReviewsState(state) {
  reviewsLoading.hidden =
    state !== "loading";

  reviewsResults.hidden =
    state !== "success";

  reviewsEmpty.hidden =
    state !== "empty";
}


/* =========================================================
   TRUST SCORE
   ========================================================= */

function applyTrustScoreStyle(
  score
) {
  trustScoreBadge.classList.remove(
    "trust-high",
    "trust-medium",
    "trust-low"
  );


  if (score == null) {
    return;
  }


  if (score >= 80) {
    trustScoreBadge.classList.add(
      "trust-high"
    );
  } else if (score >= 60) {
    trustScoreBadge.classList.add(
      "trust-medium"
    );
  } else {
    trustScoreBadge.classList.add(
      "trust-low"
    );
  }
}


/* =========================================================
   LIST RENDERING
   ========================================================= */

function createListItem(text) {
  const item =
    document.createElement("li");

  item.textContent =
    text;

  return item;
}


/* =========================================================
   REVIEW INTELLIGENCE RENDERING
   ========================================================= */

function showSampleAnalysis(message = "") {
  document.querySelectorAll(".review-preview-label").forEach(label => {
    label.textContent = message;
    label.hidden = !message;
  });
}

function renderAnalysisList(list, items, missing) {
  list.replaceChildren(...(items.length ? items : [missing]).map(createListItem));
}

function renderReviewAnalysis(data, sampleMessage = "") {
  renderAnalysisExplanations(data);
  analysisProductName.textContent = data.productName;
  reviewProductName.textContent = data.productName;
  trustScoreBadge.textContent = data.trustScore == null ? "N/A" : `${data.trustScore}%`;
  applyTrustScoreStyle(data.trustScore);
  reviewSummaryText.textContent = data.summary;
  document.getElementById("analysis-summary").textContent = data.summary;
  document.getElementById("analysis-sentiment").textContent = data.sentiment || "Not provided";
  document.getElementById("analysis-confidence").textContent = data.confidence || "Not provided";
  document.getElementById("analysis-review-count").textContent = data.totalReviews ?? "Not provided";
  document.getElementById("analysis-suspicious-percentage").textContent =
    data.suspiciousReviewPercentage == null ? "Not provided" : `${data.suspiciousReviewPercentage}%`;
  renderAnalysisList(prosList, data.pros, "No pros provided.");
  renderAnalysisList(consList, data.cons, "No cons provided.");
  renderAnalysisList(document.getElementById("analysis-pros"), data.pros, "No pros provided.");
  renderAnalysisList(document.getElementById("analysis-cons"), data.cons, "No cons provided.");
  const warnings = analysisWarnings(data);
  warnings.push(trustMessage(data.trustScore, data.suspiciousReviewPercentage));
  reviewWarning.textContent = warnings.join(" ");
  reviewWarning.hidden = warnings.length === 0;
  showSampleAnalysis(sampleMessage);
}

function isDemoProduct(productId) {
  return typeof productId === "string" && productId.startsWith("DEMO-");
}

function renderDemoReviewAnalysis(productId, productName) {
  const insights = getProductInsights(productId);
  const data = normalizeAnalysis({ productId, productName: productName || productId,
    trustScore: insights.trustScore,
    suspiciousReviewPercentage: insights.suspiciousReviewPercentage,
    summary: insights.reviewSummary, pros: insights.pros, cons: insights.cons,
    isSample: true }, productId);
  renderReviewAnalysis(data, "Built-in sample analysis — no stored analysis is available for this demo product.");
  showAnalysisState("success");
  showReviewsState("success");
}


/* =========================================================
   SELECTED PRODUCT CONNECTIONS
   ========================================================= */

analysisRetryButton.addEventListener("click", () => void productAnalysis.retry());

initializeProductDashboard({ renderProduct, showSection });

const pricingStatus = document.createElement("p");
pricingStatus.setAttribute("role", "status");
const pricingRetry = document.createElement("button");
pricingRetry.type = "button";
pricingRetry.textContent = "Retry pricing";
pricingRetry.addEventListener("click", () => void productPricing.retry());
priceHistoryEmpty.parentElement.append(pricingStatus, pricingRetry);
productPricing.subscribe(state => renderPricingState(state, {
  currentPrice, lowestPrice: lowestPriceElement,
  historyList: priceHistoryList, historyEmpty: priceHistoryEmpty,
  status: pricingStatus, retry: pricingRetry,
}));

let bestDealRequestVersion = 0;

async function loadBestDealScore(productId, retailerId) {
  const version = ++bestDealRequestVersion;

  bestDealScoreElement.textContent = "Loading...";
  bestDealStatusElement.textContent = "";

  if (!productId || !retailerId) {
    bestDealScoreElement.textContent = "Unavailable";
    bestDealStatusElement.textContent =
      "Product or retailer information is missing.";
    return;
  }

  try {
    const endpoint =
      `/api/products/${encodeURIComponent(productId)}/best-deal` +
      `?retailer_id=${encodeURIComponent(retailerId)}`;

    const data = await request(endpoint);

    // Ignore responses belonging to a previous selection.
    if (version !== bestDealRequestVersion) {
      return;
    }

    if (
      typeof data.best_deal_score !== "number" ||
      !Number.isFinite(data.best_deal_score) ||
      data.best_deal_score < 0 ||
      data.best_deal_score > 100
    ) {
      throw new Error("Invalid Best Deal Score response");
    }

    bestDealScoreElement.textContent =
      `${data.best_deal_score.toFixed(2)} / 100`;

    bestDealStatusElement.textContent =
      `Based on pricing history and a rating of ${data.average_rating}/5.`;

  } catch (error) {
    if (version !== bestDealRequestVersion) {
      return;
    }

    bestDealScoreElement.textContent = "Unavailable";

    if (error.status === 404 || error.status === 422) {
      bestDealStatusElement.textContent =
        "Insufficient pricing or rating data.";
    } else {
      bestDealStatusElement.textContent =
        "Unable to retrieve Best Deal Score.";
    }

    console.error("Best Deal Score request failed:", error);
  }
}

productSelection.subscribe(state => {
  // Invalidate outstanding BDS requests.
  bestDealRequestVersion++;

  bestDealScoreElement.textContent = "Unavailable";
  bestDealStatusElement.textContent = "";

  if (state.status !== "ready" || !state.product) {
    return;
  }

  const productId = state.product.productId;
  const retailerId = state.product.retailer;

  void loadBestDealScore(productId, retailerId);
});

function renderReviewCounts() {
  const message = reviewCountSummary(productReviews.getState(), productAnalysis.getState());
  document.querySelectorAll(".review-count-comparison").forEach(element => {
    element.textContent = message;
    element.hidden = !message;
  });
}

productReviews.subscribe(renderReviewCounts);
productAnalysis.subscribe(state => {
  // Clear old findings on loading, selection changes, errors, and Back.
  renderAnalysisExplanations(null);
  for (const id of ["analysis-summary", "analysis-sentiment", "analysis-confidence",
    "analysis-review-count", "analysis-suspicious-percentage", "analysis-pros", "analysis-cons"]) {
    document.getElementById(id).replaceChildren();
  }
  for (const element of [analysisProductName, reviewProductName, reviewSummaryText,
    prosList, consList, reviewWarning, errorMessage]) element.replaceChildren();
  trustScoreBadge.textContent = "--";
  trustScoreBadge.classList.remove("trust-high", "trust-medium", "trust-low");
  reviewWarning.hidden = true;
  showSampleAnalysis();
  showAnalysisState("empty");
  showReviewsState("empty");
  renderReviewCounts();

  const selected = productSelection.getState();
  const analysisText = document.querySelector("#analysis-empty p");
  const summaryText = document.querySelector("#reviews-empty p");
  switch (state.status) {
    case "ready": {
      const sample = state.analysis.isSample === true || selected.product?.isDemo === true;
      renderReviewAnalysis(state.analysis, sample ? "Sample product analysis — demonstration data, not a live assessment." : "");
      showAnalysisState("success");
      showReviewsState("success");
      break;
    }
    case "loading":
      showAnalysisState("loading");
      showReviewsState("loading");
      break;
    case "waiting":
      analysisText.textContent = "Waiting for the selected product to load.";
      summaryText.textContent = "Waiting for the selected product to load.";
      break;
    case "empty":
      if (selected.product?.isDemo === true && hasDemoInsights(state.productId)) {
        renderDemoReviewAnalysis(state.productId, selected.product.productName);
      } else {
        analysisText.textContent = "No analysis is available for this product yet.";
        summaryText.textContent = "No review summary is available for this product yet. Saved reviews are shown above when available.";
      }
      break;
    case "error":
      errorMessage.textContent = state.error;
      analysisRetryButton.hidden = !selected.productId;
      showAnalysisState("error");
      summaryText.textContent = "Review summary is unavailable. Saved review availability is shown above. Open Analysis to see the error and retry.";
      break;
    default:
      analysisText.textContent = "Search for a product to begin review analysis.";
      summaryText.textContent = "Search for a product to view review information.";
  }
});

void loadCurrentPageProduct();
const stopWatchingProductPage = watchProductPageChanges(() => { void loadCurrentPageProduct(); });
window.addEventListener("pagehide", stopWatchingProductPage, { once: true });

// Every tab refreshes all sections for the same selected product.
const productRefresh = createProductRefresh(productSelection, productReviews, productAnalysis, productPricing);
bindProductRefresh(productRefresh,
  [...document.querySelectorAll(".refresh-product-data")],
  [...document.querySelectorAll(".product-refresh-status")]);
