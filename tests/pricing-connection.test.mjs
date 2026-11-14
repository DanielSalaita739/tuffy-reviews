
import test, { afterEach } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { createApiClient } from "../extension/api-client.mjs";
import { createDashboardRequests } from "../extension/dashboard-requests.mjs";
import { renderSavedPricing } from "../extension/product-pricing.mjs";

// =========================================================
// TEST FIXTURE SETUP
// =========================================================

const root = fileURLToPath(new URL("../", import.meta.url));

const python =
  process.env.TUFFY_TEST_PYTHON ||
  (process.platform === "win32" ? "python" : "python3");

const fixture = spawnSync(
  python,
  ["tests/helpers/pricing_api_fixture.py"],
  {
    cwd: root,
    encoding: "utf8",
    timeout: 30000,
  }
);

assert.equal(
  fixture.status,
  0,
  `Pricing fixture failed. Set TUFFY_TEST_PYTHON to Python with backend test dependencies installed.
${fixture.error || ""}
${fixture.stderr}`
);

const responses = JSON.parse(fixture.stdout);

// =========================================================
// MOCK DOM ELEMENTS
// =========================================================

function node() {
  return {
    textContent: "",
    hidden: false,
    children: [],

    replaceChildren(...children) {
      this.children = children;
    },
  };
}

const cleanups = [];

afterEach(() => {
  for (const cleanup of cleanups.splice(0)) {
    cleanup();
  }
});

// =========================================================
// DASHBOARD TEST HARNESS
// =========================================================

function harness() {
  const requests = [];
  const overrides = new Map();

  const client = createApiClient(
    "http://fixture.test",
    async url => {
      const path = new URL(url).pathname;
      requests.push(path);

      const response =
        overrides.get(path) || responses[path];

      assert.ok(
        response,
        `Unexpected API route: ${path}`
      );

      return {
        ok:
          response.status >= 200 &&
          response.status < 300,

        status: response.status,

        json: async () =>
          structuredClone(response.body),
      };
    }
  );

  const dashboard = createDashboardRequests({
    loadProduct: id =>
      client.request(
        `/api/products/${encodeURIComponent(id)}`
      ),

    loadPricing: id =>
      client.request(
        `/api/products/${encodeURIComponent(id)}/pricing`
      ),

    // Other sections are outside this pricing contract test.
    loadReviews: async () => [],
    loadAnalysis: async () => null,
  });

  const elements = Object.fromEntries(
    [
      "currentPrice",
      "lowestPrice",
      "historyList",
      "historyEmpty",
    ].map(key => [key, node()])
  );

  cleanups.push(() => {
    dashboard.reviews.dispose();
    dashboard.analysis.dispose();
    dashboard.pricing.dispose();
  });

  return {
    dashboard,
    elements,
    requests,
    overrides,
    client,

    async select(id) {
      await dashboard.selection.select(id);

      // Drain immediately resolved transport promises.
      await new Promise(resolve =>
        setImmediate(resolve)
      );

      const state =
        dashboard.pricing.getState();

      assert.notEqual(
        state.status,
        "loading"
      );

      return state;
    },

    render() {
      renderSavedPricing(
        dashboard.pricing.getState().pricing,
        elements,
        { createElement: node }
      );
    },
  };
}

// =========================================================
// TEST 1: SAVED PRICING AND HISTORY
// =========================================================

test(
  "saved API observations reach the correct dashboard fields and history rows",
  async () => {
    const h = harness();

    const state =
      await h.select("PRICE-A");

    assert.equal(state.status, "ready");
    assert.equal(state.pricing.price, 29.99);
    assert.equal(state.pricing.lowestPrice, 19.5);

    h.render();

    assert.match(
      h.elements.currentPrice.textContent,
      /29[.,]99.*\(USD\)/
    );

    assert.match(
      h.elements.lowestPrice.textContent,
      /19[.,]50.*\(USD\)/
    );

    const rows =
      h.elements.historyList.children.map(
        item => item.textContent
      );

    assert.equal(rows.length, 2);

    assert.match(
      rows[0],
      /^2026-11-02T16:00:00\+00:00 — .*19[.,]50.*\(USD\) — Store C$/
    );

    assert.match(
      rows[1],
      /^2026-11-02T10:00:00-08:00 — .*29[.,]99.*\(USD\) — Store A$/
    );

    assert.equal(
      h.elements.historyList.hidden,
      false
    );

    assert.equal(
      h.elements.historyEmpty.hidden,
      true
    );

    assert.deepEqual(
      h.requests,
      [
        "/api/products/PRICE-A",
        "/api/products/PRICE-A/pricing",
      ]
    );
  }
);

// =========================================================
// TEST 2: PRODUCT SWITCHING
// =========================================================

test(
  "switching selected products retrieves only that product's saved prices and currency",
  async () => {
    const h = harness();

    await h.select("PRICE-A");
    h.render();

    const state =
      await h.select("PRICE-B");

    assert.equal(
      state.pricing.productId,
      "PRICE-B"
    );

    h.render();

    assert.match(
      h.elements.currentPrice.textContent,
      /81[.,]25.*\(EUR\)/
    );

    assert.match(
      h.elements.lowestPrice.textContent,
      /81[.,]25.*\(EUR\)/
    );

    assert.equal(
      h.elements.historyList.children.length,
      1
    );

    assert.match(
      h.elements.historyList.children[0].textContent,
      /^2026-11-03T09:00:00\+00:00 — .*81[.,]25.*\(EUR\) — Store B$/
    );

    assert.ok(
      h.requests.includes(
        "/api/products/PRICE-B/pricing"
      )
    );
  }
);

// =========================================================
// TEST 3: SNAPSHOT-ONLY AND MISSING PRICING
// =========================================================

test(
  "snapshot-only and absent pricing preserve unavailable values instead of inventing history",
  async () => {
    const h = harness();

    await h.select("PRICE-A");
    h.render();

    assert.equal(
      (await h.select("SNAPSHOT")).status,
      "ready"
    );

    h.render();

    assert.match(
      h.elements.currentPrice.textContent,
      /12[.,]50.*\(USD\)/
    );

    assert.equal(
      h.elements.lowestPrice.textContent,
      "Unavailable"
    );

    assert.equal(
      h.elements.historyList.children.length,
      0
    );

    assert.equal(
      h.elements.historyEmpty.hidden,
      false
    );

    assert.equal(
      (await h.select("EMPTY")).status,
      "empty"
    );

    h.render();

    assert.equal(
      h.elements.currentPrice.textContent,
      "Unavailable"
    );

    assert.equal(
      h.elements.lowestPrice.textContent,
      "Unavailable"
    );

    assert.equal(
      h.elements.historyList.hidden,
      true
    );
  }
);

// =========================================================
// TEST 4: ZERO PRICE
// =========================================================

test(
  "a saved zero price remains a valid price across the backend and extension",
  async () => {
    const h = harness();

    assert.equal(
      (await h.select("ZERO")).status,
      "ready"
    );

    h.render();

    assert.match(
      h.elements.currentPrice.textContent,
      /0[.,]00.*\(USD\)/
    );

    assert.equal(
      h.elements.lowestPrice.textContent,
      "Unavailable"
    );
  }
);

// =========================================================
// TEST 5: BACKEND 404
// =========================================================

test(
  "a backend 404 becomes an empty pricing state without retaining another product's data",
  async () => {
    const h = harness();

    await h.select("PRICE-A");

    const state =
      await h.select("MISSING");

    assert.equal(
      responses[
        "/api/products/MISSING/pricing"
      ].status,
      404
    );

    assert.equal(state.status, "empty");
    assert.equal(state.productId, "MISSING");
    assert.equal(state.pricing, null);
  }
);

// =========================================================
// TEST 6: BACKEND ERROR AND RETRY RECOVERY
// =========================================================

test(
  "invalid saved currencies produce a backend error and retry recovers after correction",
  async () => {
    const h = harness();

    const route =
      "/api/products/PRICE-A/pricing";

    // The backend returns a 503 for invalid saved currency data.
    assert.equal(
      responses["invalid-currency"].status,
      503
    );

    h.overrides.set(
      route,
      responses["invalid-currency"]
    );

    const failed =
      await h.select("PRICE-A");

    // Verify that invalid pricing data is not displayed.
    assert.equal(failed.status, "error");
    assert.equal(failed.pricing, null);

    // Updated assertion:
    // The frontend displays a safe generic error message
    // instead of exposing internal backend details.
    assert.equal(
      failed.error,
      "The pricing service is unavailable. Try again."
    );

    assert.equal(
      h.client.getState().label,
      "API issue"
    );

    // Simulate a successful backend recovery.
    h.overrides.set(
      route,
      responses.repaired
    );

    await h.dashboard.pricing.retry();

    assert.equal(
      h.dashboard.pricing.getState().status,
      "ready"
    );

    assert.equal(
      h.client.getState().label,
      "Connected"
    );

    h.render();

    // Verify corrected pricing is displayed.
    assert.match(
      h.elements.currentPrice.textContent,
      /29[.,]99.*\(USD\)/
    );
  }
);
