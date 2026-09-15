import { request } from "./api.js";

const status = document.getElementById("connection");
const badge = document.getElementById("connectionBadge");
const button = document.getElementById("check");

const tabs = document.querySelectorAll(".tab");
const sections = document.querySelectorAll(".dashboard-section");

function setActiveSection(sectionId) {
  tabs.forEach((tab) => {
    tab.classList.toggle(
      "active",
      tab.dataset.section === sectionId
    );
  });

  sections.forEach((section) => {
    section.classList.toggle(
      "active",
      section.id === sectionId
    );
  });
}

tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    setActiveSection(tab.dataset.section);
  });
});

async function checkConnection() {
  button.disabled = true;

  status.textContent = "Checking connection…";
  badge.textContent = "Checking...";
  badge.classList.remove("connected", "error");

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

    status.textContent =
      "Extension, API, and database connected.";

    badge.textContent = "Connected";
    badge.classList.add("connected");

  } catch (error) {
    status.textContent = error.message;

    badge.textContent = "Offline";
    badge.classList.add("error");

  } finally {
    button.disabled = false;
  }
}

button.addEventListener("click", checkConnection);

void checkConnection();
