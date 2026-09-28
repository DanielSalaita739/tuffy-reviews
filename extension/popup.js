import { request } from "./api.js";
<<<<<<< HEAD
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
=======
import { productSelection } from "./dashboard-state.js";
import {
  initializeProductDashboard,
  openSelectedProduct
} from "./product-dashboard.js";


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
>>>>>>> main

  try {
    const health = await request("/health");

    if (
      health.status !== "ok" ||
      health.database !== "connected"
    ) {
      throw new Error(
        "The API did not confirm the database connection."
      );
    }
<<<<<<< HEAD
    setConnectionState("Extension, API, and database connected.", "connected");
  } catch (error) {
    setConnectionState(error.message, "error");
=======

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
>>>>>>> main
  } finally {
    checkButton.disabled = false;
  }
}

<<<<<<< HEAD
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
=======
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
  selectable = true
) {
  const item =
    document.createElement("li");

  item.className =
    selectable
      ? "search-result-card"
      : "div";


  /* Product image */

  const image =
    document.createElement("img");

>>>>>>> main
  image.alt = "";
  image.width = 56;
  image.height = 56;

<<<<<<< HEAD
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
=======

  /* Image fallback */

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

    image.src = imageUrl;
  }


  /* Product details */

  const details =
    document.createElement("div");

  const name =
    document.createElement("h4");

  if (selectable) {
    const open =
      document.createElement(
        "button"
      );

    open.type = "button";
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


  /*
   * The expanded product detail view
   * displays additional product fields.
   */
  if (!selectable) {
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
        `${label}: ${
          value ||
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

>>>>>>> main
  return item;
}


async function search() {
  const version =
    ++searchVersion;

  const query =
    input.value.trim();

  resultList.replaceChildren();

<<<<<<< HEAD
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
=======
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
>>>>>>> main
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
        ? `${matches.length} product${
            matches.length === 1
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


/*
 * Editing the query invalidates
 * a pending response and previous
 * search results.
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

function applyTrustScoreStyle(
  score
) {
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

function renderReviewAnalysis(
  data
) {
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
   * Sprint 1 displays up to
   * three pros and cons.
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


  const warnings = [];


  if (
    data.totalReviews < 5
  ) {
    warnings.push(
      "Low confidence: fewer than five reviews are available."
    );
  }


  /*
   * Current suspicious-review
   * warning threshold.
   */
  if (
    data.suspiciousReviewPercentage
      >= 30
  ) {
    warnings.push(
      `${data.suspiciousReviewPercentage}% of reviews may be suspicious.`
    );
  }


  if (
    warnings.length > 0
  ) {
    reviewWarning.textContent =
      warnings.join(" ");

    reviewWarning.hidden = false;
  } else {
    reviewWarning.textContent = "";
    reviewWarning.hidden = true;
  }
}


/* =========================================================
   REVIEW INTELLIGENCE API LOADING
   ========================================================= */

/*
 * Incrementing this value invalidates
 * an older request when product
 * selection changes.
 */
let reviewVersion = 0;


async function loadReviewAnalysis(
  productId
) {
  if (!productId) {
    showAnalysisState("empty");
    showReviewsState("empty");

    return;
  }

  const version =
    ++reviewVersion;

  showAnalysisState("loading");
  showReviewsState("loading");

  try {
    const data =
      await request(
        `/api/products/${encodeURIComponent(
          productId
        )}/analysis`
      );

    /*
     * Ignore a response belonging
     * to a previously selected product.
     */
    if (
      version !==
      reviewVersion
    ) {
      return;
    }


    /*
     * Validate the API contract before
     * attempting to render it.
     */
    if (
      !data ||
      typeof data !==
        "object" ||
      typeof data.productId !==
        "string" ||
      typeof data.productName !==
        "string" ||
      !Number.isInteger(
        data.trustScore
      ) ||
      !Number.isInteger(
        data.suspiciousReviewPercentage
      ) ||
      !Number.isInteger(
        data.totalReviews
      ) ||
      typeof data.confidence !==
        "string" ||
      typeof data.summary !==
        "string" ||
      !Array.isArray(
        data.pros
      ) ||
      !Array.isArray(
        data.cons
      )
    ) {
      throw new Error(
        "Review analysis data is invalid."
      );
    }


    renderReviewAnalysis(
      data
    );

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

    errorMessage.textContent =
      error.message ||
      "Unable to load review information.";

    showAnalysisState(
      "error"
    );

    showReviewsState(
      "empty"
    );
  }
}


/* =========================================================
   REVIEW INTELLIGENCE RETRY
   ========================================================= */

analysisRetryButton.addEventListener(
  "click",
  () => {
    const {
      productId
    } =
      productSelection.getState();

    if (productId) {
      void loadReviewAnalysis(
        productId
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

<<<<<<< HEAD
checkButton.addEventListener("click", checkConnection);
void checkConnection();
=======

/* =========================================================
   SELECTED PRODUCT → REVIEW INTELLIGENCE
   ========================================================= */

productSelection.subscribe(
  (state) => {
    /*
     * Invalidate any response that
     * belongs to the previous product.
     */
    reviewVersion++;


    /*
     * Clear old analysis content.
     */
    showAnalysisState("empty");
    showReviewsState("empty");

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

    reviewWarning.hidden = true;


    /*
     * Reset pricing placeholders when
     * product selection changes.
     */
    document.getElementById(
      "current-price"
    ).textContent = "--";

    document.getElementById(
      "lowest-price"
    ).textContent = "--";


    /*
     * The old mock preview is no longer
     * used now that analysis comes from
     * the backend.
     */
    document
      .querySelectorAll(
        ".review-preview-label"
      )
      .forEach(
        (label) => {
          label.hidden = true;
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


    /*
     * No product selected.
     */
    if (
      state.status === "idle"
    ) {
      reviewsEmptyText.textContent =
        "Search for a product to view review information.";

      analysisEmptyText.textContent =
        "Search for a product to begin review analysis.";

      return;
    }


    /*
     * Product details are still loading.
     * Review Intelligence waits until
     * product selection is ready.
     */
    if (
      state.status === "loading"
    ) {
      reviewsEmptyText.textContent =
        "Waiting for the selected product to load.";

      analysisEmptyText.textContent =
        "Waiting for the selected product to load.";

      return;
    }


    /*
     * Product selection failed.
     */
    if (
      state.status === "error"
    ) {
      reviewsEmptyText.textContent =
        "Review information is unavailable for this product.";

      analysisEmptyText.textContent =
        "Analysis is unavailable for this product.";

      return;
    }


    /*
     * Product successfully selected.
     * Load Review Intelligence using the
     * shared selected Product ID.
     */
    if (
      state.status === "ready" &&
      state.productId
    ) {
      reviewsEmptyText.textContent =
        "Loading review information…";

      analysisEmptyText.textContent =
        "Loading review analysis…";

      void loadReviewAnalysis(
        state.productId
      );
    }
  }
);
>>>>>>> main
