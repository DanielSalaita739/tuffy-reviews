const buttons = document.querySelectorAll(".tab-button");
const sections = document.querySelectorAll(".tab-content");

buttons.forEach((button) => {
  button.addEventListener("click", () => {

    const selectedTab = button.dataset.tab;

    buttons.forEach((btn) => {
      btn.classList.remove("active");
    });

    sections.forEach((section) => {
      section.classList.remove("active");
    });

    button.classList.add("active");

    document
      .getElementById(selectedTab)
      .classList.add("active");
  });
});
