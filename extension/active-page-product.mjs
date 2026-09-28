function isHttpUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "http:" || url.protocol === "https:";
  } catch {
    return false;
  }
}

export function extractProductFromPage() {
  const text = value =>
    typeof value === "string" ? value.trim() : "";

  const first = (...values) =>
    values.map(text).find(Boolean) || "";

  const meta = key => {
    const element = document.querySelector(
      `meta[property="${key}"], meta[name="${key}"], meta[itemprop="${key}"]`
    );

    return text(element?.content);
  };

  const parsePrice = value => {
    if (
      typeof value === "number" &&
      Number.isFinite(value)
    ) {
      return value;
    }

    const normalized = text(
      String(value ?? "")
    )
      .replace(/[^0-9.,-]/g, "")
      .replace(/,/g, "");

    const parsed =
      Number.parseFloat(normalized);

    return Number.isFinite(parsed)
      ? parsed
      : null;
  };

  const absoluteUrl = value => {
    const candidate = text(value);

    if (!candidate) {
      return "";
    }

    try {
      return new URL(
        candidate,
        location.href
      ).href;
    } catch {
      return "";
    }
  };

  const findProductJsonLd = () => {
    for (
      const script of
      document.querySelectorAll(
        'script[type="application/ld+json"]'
      )
    ) {
      try {
        const parsed = JSON.parse(
          script.textContent || "null"
        );

        const queue =
          Array.isArray(parsed)
            ? [...parsed]
            : [parsed];

        while (queue.length) {
          const node = queue.shift();

          if (
            !node ||
            typeof node !== "object"
          ) {
            continue;
          }

          if (Array.isArray(node)) {
            queue.push(...node);
            continue;
          }

          if (node["@graph"]) {
            queue.push(node["@graph"]);
          }

          const types =
            Array.isArray(node["@type"])
              ? node["@type"]
              : [node["@type"]];

          if (
            types.some(
              type =>
                String(type)
                  .toLowerCase() ===
                "product"
            )
          ) {
            return node;
          }
        }
      } catch {
        // Invalid JSON-LD is ignored.
      }
    }

    return null;
  };

  const product =
    findProductJsonLd();

  const offer =
    Array.isArray(product?.offers)
      ? product.offers[0]
      : product?.offers;

  const aggregateOffer =
    offer &&
      typeof offer === "object"
      ? offer
      : {};

  const imageValue =
    Array.isArray(product?.image)
      ? product.image[0]
      : product?.image;

  const productName = first(
    product?.name,
    meta("og:title"),
    meta("twitter:title"),
    document.querySelector("h1")
      ?.textContent
  );

  const image = absoluteUrl(
    first(
      typeof imageValue === "object"
        ? imageValue?.url
        : imageValue,
      meta("og:image"),
      meta("twitter:image"),
      document.querySelector(
        '[itemprop="image"]'
      )?.src
    )
  );

  const price = parsePrice(
    first(
      aggregateOffer.price,
      aggregateOffer.lowPrice,
      meta("product:price:amount"),
      meta("price"),
      document.querySelector(
        '[itemprop="price"]'
      )?.getAttribute("content"),
      document.querySelector(
        '[itemprop="price"]'
      )?.textContent
    )
  );

  const currency = first(
    aggregateOffer.priceCurrency,
    meta("product:price:currency"),
    meta("priceCurrency"),
    document.querySelector(
      '[itemprop="priceCurrency"]'
    )?.getAttribute("content")
  ).toUpperCase();

  const brand = first(
    typeof product?.brand ===
      "object"
      ? product.brand?.name
      : product?.brand,
    meta("brand")
  );

  const ratingValue =
    product?.aggregateRating
      ?.ratingValue;

  const rating =
    Number.isFinite(
      Number(ratingValue)
    )
      ? Number(ratingValue)
      : null;

  const hasProductSignals =
    Boolean(product) ||
    Boolean(
      document.querySelector(
        '[itemtype*="schema.org/Product"], [itemprop="price"], meta[property="product:price:amount"]'
      )
    );

  if (
    !hasProductSignals ||
    !productName
  ) {
    return {
      status: "unsupported",
      pageUrl: location.href,
      retailer:
        location.hostname.replace(
          /^www\./,
          ""
        )
    };
  }

  return {
    status: "ready",

    product: {
      productId: "active-page",
      productName,
      image,

      retailer:
        location.hostname.replace(
          /^www\./,
          ""
        ),

      price,
      currency: currency || "USD",
      rating,
      brand,
      productUrl: location.href,
      source: "active-page"
    }
  };
}

export async function detectActivePageProduct() {
  if (
    !globalThis.chrome?.tabs?.query ||
    !globalThis.chrome?.scripting
      ?.executeScript
  ) {
    throw new Error(
      "Active-page detection is available only when this page runs as the browser extension popup."
    );
  }

  const [tab] =
    await chrome.tabs.query({
      active: true,
      currentWindow: true
    });

  if (
    !tab?.id ||
    !isHttpUrl(tab.url || "")
  ) {
    return {
      status: "unsupported",
      pageUrl: tab?.url || ""
    };
  }

  try {
    const [result] =
      await chrome.scripting
        .executeScript({
          target: {
            tabId: tab.id
          },

          func: extractProductFromPage
        });

    return (
      result?.result || {
        status: "unsupported",
        pageUrl: tab.url
      }
    );
  } catch (error) {
    const message = String(
      error?.message ||
      "Unable to read this page."
    );

    if (
      /Cannot access|chrome:\/\/|edge:\/\/|extensions gallery/i.test(
        message
      )
    ) {
      return {
        status: "unsupported",
        pageUrl: tab.url
      };
    }

    throw new Error(message);
  }
}
