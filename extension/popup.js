import { request } from "./api.js";
import { productSelection } from "./dashboard-state.js";
import { initializeProductDashboard, openSelectedProduct } from "./product-dashboard.js";


/* =========================================================
   SYSTEM CONNECTION
   ========================================================= */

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
      throw new Error(
        "The API did not confirm the database connection."
      );
    }

    status.textContent =
      "Extension, API, and database connected.";

    connectionBadge.textContent = "Connected";
    connectionBadge.className =
      "status-badge connected";
  } catch (error) {
    status.textContent = error.message;

    connectionBadge.textContent = "Unavailable";
    connectionBadge.className =
      "status-badge error";
  } finally {
    button.disabled = false;
  }
}

button.addEventListener("click", checkConnection);

void checkConnection();


/* =========================================================
   DASHBOARD TAB NAVIGATION
   ========================================================= */

const tabs = document.querySelectorAll(".tab");

const dashboardSections =
  document.querySelectorAll(".dashboard-section");

function showSection(sectionId) {
  tabs.forEach(tab => {
    const active = tab.dataset.section === sectionId;
    tab.classList.toggle("active", active);
    if (active) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  });
  dashboardSections.forEach(section => {
    section.classList.toggle("active", section.id === sectionId);
  });
}

tabs.forEach(tab => {
  tab.addEventListener("click", () => showSection(tab.dataset.section));
});
showSection("product-section");


/* =========================================================
   PRODUCT SEARCH
   ========================================================= */

const resultList =
  document.getElementById("search-results-list");

const searchStatus =
  document.getElementById("search-status");

const input =
  document.getElementById("search-query");

const retryButton =
  document.getElementById("search-retry");

let searchVersion = 0;


function renderProduct(product, selectable = true) {
  const item = document.createElement(selectable ? "li" : "div");

  item.className = "search-result-card";


  /* Product image */

  const image = document.createElement("img");

  image.alt = "";
  image.width = 56;
  image.height = 56;


  /* Image fallback */

  const placeholder =
    document.createElement("span");

  placeholder.className =
    "search-image-placeholder";

  placeholder.textContent = "No image";


  let imageUrl;

  try {
    const candidate =
      new URL(product.image, location.href);

    if (
      product.image &&
      [
        "https:",
        "chrome-extension:"
      ].includes(candidate.protocol)
    ) {
      imageUrl = candidate.href;
    }
  } catch {
    /* Missing or invalid images use the placeholder. */
  }


  if (imageUrl) {
    image.addEventListener(
      "error",
      () => image.replaceWith(placeholder),
      { once: true }
    );

    image.src = imageUrl;
  }


  /* Product details */

  const details =
    document.createElement("div");

  const name =
    document.createElement("h4");

  if (selectable) {
    const open = document.createElement("button");
    open.type = "button";
    open.className = "open-product";
    open.textContent = product.productName;
    open.setAttribute("aria-label", `Open ${product.productName}`);
    open.addEventListener("click", () => openSelectedProduct(product.productId, open));
    name.append(open);
  } else {
    name.textContent = product.productName;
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
    Number.isFinite(product.price) &&
    product.currency
  ) {
    try {
      price.textContent =
        new Intl.NumberFormat(
          "en-US",
          {
            style: "currency",
            currency: product.currency
          }
        ).format(product.price);
    } catch {
      /* Keep unavailable message for invalid currency. */
    }
  }


  const rating =
    document.createElement("p");

  rating.textContent =
    product.rating == null
      ? "Rating unavailable"
      : `Rating: ${product.rating} / 5`;


  details.append(
    name,
    retailer,
    price,
    rating
  );

  if (!selectable) {
    for (const [label, value] of [["Product ID", product.productId], ["Brand", product.brand], ["Product link", product.productUrl]]) {
      const field = document.createElement("p");
      field.textContent = `${label}: ${value || "Unavailable"}`;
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
  const version = ++searchVersion;

  const query =
    input.value.trim();


  resultList.replaceChildren();

  retryButton.hidden = true;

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
        `/api/products?q=${encodeURIComponent(query)}`
      );


    if (version !== searchVersion) {
      return;
    }


    if (!Array.isArray(matches)) {
      throw new Error(
        "Search results could not be loaded. Try again."
      );
    }


    resultList.replaceChildren(
      ...matches.map(product => renderProduct(product))
    );


    searchStatus.textContent =
      matches.length
        ? `${matches.length} product${
            matches.length === 1
              ? ""
              : "s"
          } found.`
        : "No matching products found. Try another name or a saved product link.";
  } catch (error) {
    if (version !== searchVersion) {
      return;
    }


    searchStatus.textContent =
      error.message;


    if (
      error.status === 400 ||
      error.status === 422
    ) {
      input.setAttribute(
        "aria-invalid",
        "true"
      );
    } else {
      retryButton.hidden = false;
    }
  } finally {
    if (version === searchVersion) {
      resultList.setAttribute(
        "aria-busy",
        "false"
      );
    }
  }
}


document
  .getElementById("search-form")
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


/*
 * Editing the query invalidates a pending
 * response and any previous results.
 */
input.addEventListener(
  "input",
  () => {
    searchVersion++;

    resultList.replaceChildren();

    resultList.setAttribute(
      "aria-busy",
      "false"
    );

    retryButton.hidden = true;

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


/* Analysis states */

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


/* Analysis content */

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


/* Review tab states */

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


/* Review tab content */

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

function applyTrustScoreStyle(score) {
  trustScoreBadge.classList.remove(
    "trust-high",
    "trust-medium",
    "trust-low"
  );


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
   REVIEW LIST RENDERING
   ========================================================= */

function createListItem(text) {
  const item =
    document.createElement("li");

  item.textContent = text;

  return item;
}


/* =========================================================
   REVIEW INTELLIGENCE RENDERING
   ========================================================= */

function renderReviewAnalysis(data) {
  analysisProductName.textContent =
    data.productName;

  reviewProductName.textContent =
    data.productName;


  trustScoreBadge.textContent =
    `${data.trustScore}%`;


  applyTrustScoreStyle(
    data.trustScore
  );


  reviewSummaryText.textContent =
    data.summary;


  /*
   * Sprint 1 acceptance criteria allows
   * up to three displayed pros and cons.
   */
  prosList.replaceChildren(
    ...data.pros
      .slice(0, 3)
      .map(createListItem)
  );


  consList.replaceChildren(
    ...data.cons
      .slice(0, 3)
      .map(createListItem)
  );


  /*
   * Warning messages can contain both
   * low-confidence and suspicious-review
   * information.
   */
  const warnings = [];


  if (data.totalReviews < 5) {
    warnings.push(
      "Low confidence: fewer than five reviews are available."
    );
  }


  /*
   * Sprint 1 did not define an exact
   * suspicious-review threshold.
   * 30% is used as the current warning
   * threshold and can be changed later.
   */
  if (
    data.suspiciousReviewPercentage >= 30
  ) {
    warnings.push(
      `${data.suspiciousReviewPercentage}% of reviews may be suspicious.`
    );
  }


  if (warnings.length > 0) {
    reviewWarning.textContent =
      warnings.join(" ");

    reviewWarning.hidden = false;
  } else {
    reviewWarning.textContent = "";

    reviewWarning.hidden = true;
  }
}


/* =========================================================
   REVIEW INTELLIGENCE MOCK LOADING
   ========================================================= */

let reviewVersion = 0;
let reviewController;

async function loadReviewAnalysis() {
  if (productSelection.getState().status !== "idle") return;
  const version = ++reviewVersion;
  reviewController?.abort();
  showAnalysisState("loading");
  showReviewsState("loading");


  /*
   * Use the extension URL when running
   * inside Chrome.
   *
   * The fallback makes local development
   * easier if the file is opened in a
   * normal browser environment.
   */
  const mockUrl =
    globalThis.chrome?.runtime?.getURL
      ? globalThis.chrome.runtime.getURL(
          "mock-data/review-analysis.json"
        )
      : "./mock-data/review-analysis.json";


  const controller =
    new AbortController();
  reviewController = controller;


  /*
   * Sprint 1 requires a timeout after
   * five seconds.
   */
  const timeout =
    setTimeout(
      () => controller.abort(),
      5000
    );


  try {
    const response =
      await fetch(
        mockUrl,
        {
          signal: controller.signal
        }
      );


    if (!response.ok) {
      throw new Error(
        "Unable to load review analysis."
      );
    }


    const data =
      await response.json();
    if (version !== reviewVersion) return;


    /*
     * Basic contract validation prevents
     * malformed mock data from crashing
     * the popup.
     */
    if (
      !data ||
      typeof data !== "object" ||
      typeof data.productName !== "string" ||
      !Number.isInteger(data.trustScore) ||
      !Number.isInteger(
        data.suspiciousReviewPercentage
      ) ||
      !Number.isInteger(
        data.totalReviews
      ) ||
      typeof data.summary !== "string" ||
      !Array.isArray(data.pros) ||
      !Array.isArray(data.cons)
    ) {
      throw new Error(
        "Review analysis data is invalid."
      );
    }


    renderReviewAnalysis(data);


    showAnalysisState("success");
    showReviewsState("success");
  } catch (error) {
    if (version !== reviewVersion) return;
    if (error.name === "AbortError") {
      errorMessage.textContent =
        "Review analysis timed out after 5 seconds.";
    } else {
      errorMessage.textContent =
        error.message ||
        "Unable to load review information.";
    }


    showAnalysisState("error");

    /*
     * Reviews do not currently have their
     * own error panel, so return that tab
     * to its empty state.
     */
    showReviewsState("empty");
  } finally {
    clearTimeout(timeout);
  }
}


/* =========================================================
   REVIEW INTELLIGENCE RETRY
   ========================================================= */

analysisRetryButton.addEventListener(
  "click",
  () => {
    void loadReviewAnalysis();
  }
);


/* =========================================================
   INITIAL REVIEW INTELLIGENCE LOAD
   ========================================================= */

initializeProductDashboard({ renderProduct, showSection });

// The existing mock preview belongs to no selected product. Invalidate it on
// selection changes so a late preview cannot overwrite a product's empty state.
productSelection.subscribe(state => {
  reviewVersion++;
  reviewController?.abort();
  showAnalysisState("empty");
  showReviewsState("empty");
  for (const element of [analysisProductName, reviewProductName, reviewSummaryText, prosList, consList, reviewWarning, errorMessage]) {
    element.replaceChildren();
  }
  trustScoreBadge.textContent = "--";
  trustScoreBadge.classList.remove("trust-high", "trust-medium", "trust-low");
  reviewWarning.hidden = true;
  document.getElementById("current-price").textContent = "--";
  document.getElementById("lowest-price").textContent = "--";
  const preview = state.status === "idle";
  document.querySelectorAll(".review-preview-label").forEach(label => { label.hidden = !preview; });
  document.querySelector("#reviews-empty p").textContent = preview
    ? "Sample reviews are unavailable. Open Analysis to retry."
    : "Reviews are not connected for this product yet.";
  document.querySelector("#analysis-empty p").textContent = preview
    ? "Sample analysis is unavailable."
    : "Analysis is not connected for this product yet.";
  if (preview) void loadReviewAnalysis();
});
