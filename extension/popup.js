import { request } from "./api.js";


/* =========================================================
   ELEMENT REFERENCES
   ========================================================= */

const connectionStatus =
  document.getElementById("connection");

const connectionBadge =
  document.getElementById("connection-badge");

const connectionButton =
  document.getElementById("check");


const tabs =
  document.querySelectorAll(".tab");

const dashboardSections =
  document.querySelectorAll(".dashboard-section");


const searchForm =
  document.getElementById("search-form");

const searchInput =
  document.getElementById("search-query");

const searchButton =
  document.getElementById("search-button");

const searchStatus =
  document.getElementById("search-status");

const searchResultsList =
  document.getElementById("search-results-list");


const reviewsEmpty =
  document.getElementById("reviews-empty");

const reviewsLoading =
  document.getElementById("reviews-loading");

const reviewsResults =
  document.getElementById("reviews-results");


const analysisEmpty =
  document.getElementById("analysis-empty");

const analysisLoading =
  document.getElementById("loading-state");

const analysisResults =
  document.getElementById("results-state");

const analysisError =
  document.getElementById("error-state");

const retryReview =
  document.getElementById("retry-review");


/* =========================================================
   DASHBOARD NAVIGATION
   ========================================================= */

function openSection(sectionId) {

  dashboardSections.forEach((section) => {

    section.classList.toggle(
      "active",
      section.id === sectionId
    );

  });


  tabs.forEach((tab) => {

    tab.classList.toggle(
      "active",
      tab.dataset.section === sectionId
    );

  });

}


tabs.forEach((tab) => {

  tab.addEventListener("click", () => {

    openSection(tab.dataset.section);

  });

});


/* =========================================================
   API / DATABASE CONNECTION
   Keeps teammate's original functionality
   ========================================================= */

async function checkConnection() {

  connectionButton.disabled = true;

  connectionStatus.textContent =
    "Checking connection...";

  connectionBadge.textContent =
    "Checking...";

  connectionBadge.classList.remove(
    "connected",
    "error"
  );


  try {

    const health =
      await request("/health");


    if (
      health.status !== "ok" ||
      health.database !== "connected"
    ) {

      throw new Error(
        "API or database unavailable."
      );

    }


    connectionStatus.textContent =
      "Extension, API, and database connected.";

    connectionBadge.textContent =
      "Connected";

    connectionBadge.classList.add(
      "connected"
    );

  }

  catch (error) {

    connectionStatus.textContent =
      error.message;

    connectionBadge.textContent =
      "Offline";

    connectionBadge.classList.add(
      "error"
    );

  }

  finally {

    connectionButton.disabled = false;

  }

}


connectionButton.addEventListener(
  "click",
  checkConnection
);


/* =========================================================
   SEARCH
   ========================================================= */

async function handleSearch(event) {

  event.preventDefault();


  const query =
    searchInput.value.trim();


  if (!query) {

    searchStatus.textContent =
      "Enter a product name or product URL.";

    searchInput.focus();

    return;

  }


  searchButton.disabled = true;

  searchStatus.textContent =
    `Searching for "${query}"...`;

  searchResultsList.replaceChildren();


  try {

    /*
     * Replace this mock result with:
     *
     * const result =
     *   await request(
     *     `/products/search?q=${encodeURIComponent(query)}`
     *   );
     *
     * once the team's search endpoint exists.
     */


    const demoProduct = {

      name: query,

      retailer:
        query.startsWith("http")
          ? "Detected retailer"
          : "Demo retailer",

      price: 349.99,

      trustScore: 87,

      summary:
        "Customers generally report strong product quality and a positive overall experience.",

      pros: [
        "Strong overall reviews",
        "Good product quality",
        "Positive customer feedback"
      ],

      cons: [
        "Price may be higher than alternatives",
        "Some mixed customer experiences"
      ]

    };


    displayProductResult(demoProduct);


    searchStatus.textContent =
      "1 product found.";


    /*
     * This demonstrates that one dashboard feature
     * is connected across Product, Reviews,
     * Analysis, and Pricing.
     */

    populateReviewDashboard(demoProduct);

    populateAnalysisDashboard(demoProduct);

    populatePricingDashboard(demoProduct);

  }

  catch (error) {

    searchStatus.textContent =
      error.message;

  }

  finally {

    searchButton.disabled = false;

  }

}


searchForm.addEventListener(
  "submit",
  handleSearch
);


/* =========================================================
   PRODUCT SEARCH RESULT
   ========================================================= */

function displayProductResult(product) {

  const card =
    document.createElement("article");

  card.className = "card";


  const title =
    document.createElement("h3");

  title.textContent =
    product.name;


  const retailer =
    document.createElement("p");

  retailer.textContent =
    `Retailer: ${product.retailer}`;


  const price =
    document.createElement("p");

  price.textContent =
    `Current price: $${product.price.toFixed(2)}`;


  card.append(
    title,
    retailer,
    price
  );


  searchResultsList.append(card);

}


/* =========================================================
   REVIEWS DASHBOARD
   ========================================================= */

function populateReviewDashboard(product) {

  reviewsEmpty.hidden = true;

  reviewsLoading.hidden = true;

  reviewsResults.hidden = false;


  document.getElementById(
    "review-product-name"
  ).textContent =
    product.name;


  document.getElementById(
    "review-summary-text"
  ).textContent =
    product.summary;


  populateList(
    "pros-list",
    product.pros
  );


  populateList(
    "cons-list",
    product.cons
  );

}


/* =========================================================
   ANALYSIS DASHBOARD
   ========================================================= */

function populateAnalysisDashboard(product) {

  analysisEmpty.hidden = true;

  analysisLoading.hidden = true;

  analysisError.hidden = true;

  analysisResults.hidden = false;


  document.getElementById(
    "product-name"
  ).textContent =
    product.name;


  document.getElementById(
    "trust-score"
  ).textContent =
    product.trustScore;


  const warning =
    document.getElementById(
      "review-warning"
    );


  if (product.trustScore < 70) {

    warning.hidden = false;

    warning.textContent =
      "Some reviews may require additional verification.";

  }

  else {

    warning.hidden = true;

  }

}


/* =========================================================
   PRICING DASHBOARD
   ========================================================= */

function populatePricingDashboard(product) {

  document.getElementById(
    "current-price"
  ).textContent =
    `$${product.price.toFixed(2)}`;


  /*
   * Placeholder value until real
   * price history is connected.
   */

  document.getElementById(
    "lowest-price"
  ).textContent =
    `$${(product.price - 25).toFixed(2)}`;

}


/* =========================================================
   SHARED UTILITIES
   ========================================================= */

function populateList(elementId, items) {

  const list =
    document.getElementById(elementId);


  list.replaceChildren();


  items.forEach((item) => {

    const listItem =
      document.createElement("li");

    listItem.textContent =
      item;

    list.append(listItem);

  });

}


/* =========================================================
   RETRY ANALYSIS
   ========================================================= */

retryReview.addEventListener(
  "click",
  () => {

    analysisError.hidden = true;

    analysisEmpty.hidden = false;

    openSection("product-section");

  }
);


/* =========================================================
   INITIAL LOAD
   ========================================================= */

void checkConnection();

// Card 1 provides the form only. Product lookup and API wiring are later cards.
document.getElementById("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  document.getElementById("search-status").textContent =
    "Product search is coming soon.";
});
