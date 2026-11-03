function optionalText(value) {
  return typeof value === "string" ? value.trim() : "";
}

export function renderReview(review, index, document = globalThis.document) {
  const item = document.createElement("li");
  item.className = "card saved-review";

  const heading = document.createElement("h4");
  heading.textContent = optionalText(review.title) || `Review ${index + 1}`;

  const details = document.createElement("dl");
  details.className = "saved-review-details";
  const rating = Number.isFinite(review.rating) && review.rating >= 0 && review.rating <= 5
    ? `${review.rating} / 5` : "Unavailable";
  for (const [label, value] of [
    ["Rating", rating],
    ["Source", optionalText(review.source) || "Unavailable"],
    ["Date", optionalText(review.date) || "Unavailable"],
    ["Purchase verification", review.verifiedPurchase === true ? "Verified purchase"
      : review.verifiedPurchase === false ? "Not verified" : "Unavailable"],
  ]) {
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    description.textContent = value;
    details.append(term, description);
  }

  const text = document.createElement("p");
  text.className = "saved-review-text";
  // Review content is untrusted text; never interpret it as HTML.
  text.textContent = optionalText(review.text) || "No written review provided.";

  item.append(heading);
  if (optionalText(review.reviewerName)) {
    const author = document.createElement("p");
    author.className = "muted saved-review-author";
    author.textContent = `By ${optionalText(review.reviewerName)}`;
    item.append(author);
  }
  item.append(details, text);
  const sourceUrl = safeReviewSourceUrl(review.sourceUrl);
  if (sourceUrl) {
    const link = document.createElement("a");
    link.textContent = "View original review source";
    link.href = sourceUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    item.append(link);
  }
  return item;
}

// Only explicit web URLs from stored reviews may become clickable links.
export function safeReviewSourceUrl(value) {
  if (typeof value !== "string") return null;
  try {
    const url = new URL(value);
    return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password
      ? url.href : null;
  } catch { return null; }
}
