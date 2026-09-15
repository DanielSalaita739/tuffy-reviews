import { searchProducts } from "./product-search.mjs";
import { request } from "./api.js";

const status = document.getElementById("connection");
const button = document.getElementById("check");

async function checkConnection() {
  button.disabled = true;
  status.textContent = "Checking connection…";
  try {
    const health = await request("/health");
    if (health.status !== "ok" || health.database !== "connected") {
      throw new Error("The API did not confirm the database connection.");
    }
    status.textContent = "Extension, API, and database connected.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

button.addEventListener("click", checkConnection);
void checkConnection();

// Render plain list items: product selection belongs to a later card.
const resultList = document.getElementById("search-results-list");
const searchStatus = document.getElementById("search-status");

function renderProduct(product) {
  const item = document.createElement("li");
  item.className = "search-product";
  const image = document.createElement("img");
  image.src = product.image;
  image.alt = ""; // Decorative sample illustration; the name is alongside it.
  image.width = 56;
  image.height = 56;
  const details = document.createElement("div");
  const name = document.createElement("h4");
  name.textContent = product.productName;
  const retailer = document.createElement("p");
  retailer.textContent = product.retailer || "Retailer unavailable";
  const price = document.createElement("p");
  price.textContent = product.price == null ? "Price unavailable" : new Intl.NumberFormat("en-US", { style: "currency", currency: product.currency }).format(product.price);
  const rating = document.createElement("p");
  rating.textContent = product.rating == null ? "Rating unavailable" : `Rating: ${product.rating} / 5`;
  details.append(name, retailer, price, rating);
  item.append(image, details);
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
      ? `${matches.length} sample product${matches.length === 1 ? "" : "s"} found.`
      : "No sample products match. Try headphones or keyboard.";
  } catch (error) {
    input.setAttribute("aria-invalid", "true");
    searchStatus.textContent = error.message;
  }
});
