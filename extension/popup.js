import "./review-connection.js";
import { request } from "./api.js";
import { normalizeAnalysis, analysisWarnings } from "./analysis-data.mjs";
import { detectActivePageProduct } from "./active-page-product.mjs";

import {
  getProductInsights,
  hasDemoInsights,
  lowestPrice,
  trustMessage
} from "./sprint2-dashboard.mjs";

import { productSelection } from "./dashboard-state.js";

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


async function checkConnection() {
  button.disabled = true;

  status.textContent =
    "Checking connection…";

  connectionBadge.textContent =
    "Checking…";

  connectionBadge.className =
    "status-badge";

  try {
    const health =
      await request("/health");

    if (
      health.status !== "ok" ||
      health.database !== "connected"
    ) {
      throw new Error(
        "The API did not confirm the database connection."
      );
    }

    status.textContent =
      "Extension, API, and database connected.";

    connectionBadge.textContent =
      "Connected";

    connectionBadge.className =
      "status-badge connected";
  } catch (error) {
    status.textContent =
      error.message ||
      "Unable to connect to the API.";

    connectionBadge.textContent =
      "Unavailable";

    connectionBadge.className =
      "status-badge error";
  } finally {
    button.disabled = false;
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


async function loadCurrentPageProduct() {
  showCurrentPageState(
    "loading"
  );

  currentPageCard
    .replaceChildren();

  try {
    const result =
      await detectActivePageProduct();

    if (
      result.status !== "ready" ||
      !result.product
    ) {
      currentPageErrorMessage.textContent =
        "No supported product information was found on this tab. Open a product page or use the saved-product search below.";

      showCurrentPageState(
        "error"
      );

      return;
    }

    currentPageCard.append(
      renderProduct(
        result.product,
        false,
        { compact: true }
      )
    );

    showCurrentPageState(
      "ready"
    );
  } catch (error) {
    currentPageErrorMessage.textContent =
      error.message ||
      "Unable to read product information from this tab.";

    showCurrentPageState(
      "error"
    );
  }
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
   PRICE HELPERS
   ========================================================= */

const demoCurrencyFormatter =
  new Intl.NumberFormat(
    "en-US",
    {
      style: "currency",
      currency: "USD"
    }
  );


function formatDemoPrice(value) {
  return value == null
    ? "Unavailable"
    : demoCurrencyFormatter.format(
      value
    );
}


function clearPricing() {
  currentPrice.textContent =
    "--";

  lowestPriceElement.textContent =
    "--";

  priceHistoryList.replaceChildren();

  priceHistoryList.hidden =
    true;

  priceHistoryEmpty.hidden =
    false;

  priceHistoryEmpty.textContent =
    "No price history is available for this product.";
}


function renderDemoPricing(
  productId
) {
  const insights =
    getProductInsights(
      productId
    );

  const prices =
    insights.priceHistory;

  const minimum =
    lowestPrice(
      prices
    );


  lowestPriceElement.textContent =
    formatDemoPrice(
      minimum
    );


  priceHistoryList.replaceChildren();


  if (prices.length === 0) {
    priceHistoryList.hidden =
      true;

    priceHistoryEmpty.hidden =
      false;

    priceHistoryEmpty.textContent =
      "No sample price history is available for this product.";

    return;
  }


  priceHistoryEmpty.hidden =
    true;

  priceHistoryList.hidden =
    false;


  prices.forEach(
    (price, index) => {
      const item =
        document.createElement(
          "li"
        );

      item.textContent =
        `Observation ${index + 1}: ${formatDemoPrice(
          price
        )}`;

      priceHistoryList.append(
        item
      );
    }
  );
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
  analysisProductName.textContent = data.productName;
  reviewProductName.textContent = data.productName;
  trustScoreBadge.textContent = data.trustScore == null ? "N/A" : `${data.trustScore}%`;
  applyTrustScoreStyle(data.trustScore);
  reviewSummaryText.textContent = data.summary;
  document.getElementById("analysis-summary").textContent = data.summary;
  document.getElementById("analysis-sentiment").textContent = data.sentiment || "Not provided";
  document.getElementById("analysis-confidence").textContent = data.confidence || "Not provided";
  document.getElementById("analysis-review-count").textContent = data.totalReviews ?? "Not provided";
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
  renderDemoPricing(productId);
  showAnalysisState("success");
  showReviewsState("success");
}


/* =========================================================
   REVIEW INTELLIGENCE API LOADING
   ========================================================= */

let reviewVersion = 0;


async function loadReviewAnalysis(
  productId,
  productName = ""
) {
  if (!productId) {
    showAnalysisState(
      "empty"
    );

    showReviewsState(
      "empty"
    );

    return;
  }


  const version =
    ++reviewVersion;

  showSampleAnalysis();

  showAnalysisState(
    "loading"
  );

  showReviewsState(
    "loading"
  );


  try {
    const data =
      await request(
        `/api/products/${encodeURIComponent(
          productId
        )}/analysis`
      );


    if (
      version !==
      reviewVersion
    ) {
      return;
    }


    const analysis = normalizeAnalysis(data, productId);
    const sample = analysis.isSample === true || productSelection.getState().product?.isDemo === true;
    renderReviewAnalysis(analysis, sample ? "Sample product analysis — demonstration data, not a live assessment." : "");


    if (
      isDemoProduct(
        productId
      )
    ) {
      renderDemoPricing(
        productId
      );
    }


    showAnalysisState(
      "success"
    );

    showReviewsState(
      "success"
    );
  } catch (error) {
    if (
      version !==
      reviewVersion
    ) {
      return;
    }


    if (error.status === 404) {
      if (productSelection.getState().product?.isDemo === true && hasDemoInsights(productId)) {
        renderDemoReviewAnalysis(productId, productName);
      } else {
        document.querySelector("#analysis-empty p").textContent = "No analysis is available for this product yet.";
        document.querySelector("#reviews-empty p").textContent = "No review summary is available for this product yet.";
        showAnalysisState("empty");
        showReviewsState("empty");
      }
      return;
    }

    errorMessage.textContent =
      error.message ||
      "Unable to load review information.";


    showAnalysisState(
      "error"
    );

    document.querySelector("#reviews-empty p").textContent =
      "Review summary is unavailable. Saved review availability is shown above.";
    showReviewsState("empty");
  }
}


/* =========================================================
   REVIEW INTELLIGENCE RETRY
   ========================================================= */

analysisRetryButton.addEventListener(
  "click",
  () => {
    const state =
      productSelection.getState();

    if (
      state.productId
    ) {
      void loadReviewAnalysis(
        state.productId,
        state.product?.productName ||
        ""
      );
    }
  }
);


/* =========================================================
   PRODUCT DASHBOARD INITIALIZATION
   ========================================================= */

initializeProductDashboard({
  renderProduct,
  showSection
});


void loadCurrentPageProduct();


/* =========================================================
   SELECTED PRODUCT → REVIEW INTELLIGENCE
   ========================================================= */

productSelection.subscribe(
  (state) => {
    reviewVersion++;
    for (const id of ["analysis-summary", "analysis-sentiment", "analysis-confidence", "analysis-review-count", "analysis-pros", "analysis-cons"]) {
      document.getElementById(id).replaceChildren();
    }


    showAnalysisState(
      "empty"
    );

    showReviewsState(
      "empty"
    );


    analysisProductName
      .replaceChildren();

    reviewProductName
      .replaceChildren();

    reviewSummaryText
      .replaceChildren();

    prosList
      .replaceChildren();

    consList
      .replaceChildren();

    reviewWarning
      .replaceChildren();

    errorMessage
      .replaceChildren();


    trustScoreBadge.textContent =
      "--";

    trustScoreBadge.classList.remove(
      "trust-high",
      "trust-medium",
      "trust-low"
    );

    reviewWarning.hidden =
      true;


    clearPricing();


    document
      .querySelectorAll(
        ".review-preview-label"
      )
      .forEach(
        (label) => {
          label.hidden =
            true;
        }
      );


    const reviewsEmptyText =
      document.querySelector(
        "#reviews-empty p"
      );

    const analysisEmptyText =
      document.querySelector(
        "#analysis-empty p"
      );


    if (
      state.status === "idle"
    ) {
      reviewsEmptyText.textContent =
        "Search for a product to view review information.";

      analysisEmptyText.textContent =
        "Search for a product to begin review analysis.";

      return;
    }


    if (
      state.status === "loading"
    ) {
      reviewsEmptyText.textContent =
        "Waiting for the selected product to load.";

      analysisEmptyText.textContent =
        "Waiting for the selected product to load.";

      return;
    }


    if (
      state.status === "error"
    ) {
      reviewsEmptyText.textContent =
        "Review information is unavailable for this product.";

      analysisEmptyText.textContent =
        "Analysis is unavailable for this product.";

      return;
    }


    if (
      state.status === "ready" &&
      state.productId
    ) {
      reviewsEmptyText.textContent =
        "Loading review information…";

      analysisEmptyText.textContent =
        "Loading review analysis…";


      if (
        isDemoProduct(
          state.productId
        )
      ) {
        renderDemoPricing(
          state.productId
        );
      }


      void loadReviewAnalysis(
        state.productId,
        state.product?.productName ||
        ""
      );
    }
  }
);
