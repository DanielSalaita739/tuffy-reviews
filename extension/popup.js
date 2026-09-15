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

// Card 1 provides the form only. Product lookup and API wiring are later cards.
document.getElementById("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  document.getElementById("search-status").textContent =
    "Product search is coming soon.";
});
